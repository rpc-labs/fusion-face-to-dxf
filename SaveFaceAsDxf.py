import adsk.core, adsk.fusion, traceback
import os
import sys

try:
    script_dir = os.path.dirname(os.path.abspath(__file__))
    if script_dir not in sys.path:
        sys.path.insert(0, script_dir)
except:
    pass
import clipboard

handlers = []
_app = None
_ui = None

CommandIdSaveDialog = 'SaveFaceAsDXFCmd_Dialog'
CommandNameSaveDialog = 'Save Face as DXF...'
CommandDescriptionSaveDialog = 'Saves the selected face as a DXF file, prompting for location.'
CommandResources = './resources'

CommandIdQuickSave = 'SaveFaceAsDXFCmd_Quick'
CommandNameQuickSave = 'Copy DXF'
CommandDescriptionQuickSave = 'Copies the DXF file to the clipboard.'

PanelId = 'SaveFaceAsDXFPanel'
PanelName = 'SaveFace'

def CopyFileToClipboard(filePath):
    # for now this only supports windows (I don't have a mac)
    if sys.platform.startswith('win'):
        msgs = [] 
        
        # revert to clipboard.CopyFileToClipboardWin1 if things don't work
        success = clipboard.CopyFileToClipboardWin2(filePath, msgs)
        for msg in msgs:
            _app.log(msg)
        
        if success:
             _app.log(f"File path copied to clipboard: {filePath}")
             _app.userInterface.messageBox(f'DXF file path copied to clipboard', 'Copy Successful')
        else:
             _app.log("ERROR: Failed to copy file path using ctypes API. See clipboard diagnostics above.")
             _app.userInterface.messageBox('Error: Failed to copy file path to clipboard.', 'Copy Failed')
    else:
        _app.log("Error: Clipboard copy only works on Windows for now.")

def ExecuteDxfExport(selectedFace, component, outputPath, successMessageFunc):
    sketch = None
    try:
        des = _app.activeDocument.design
        sketches = component.sketches
        
        # create a new sketch
        sketch = sketches.add(selectedFace)

        # project old geometry
        sketch.project(selectedFace)

        # export it
        exportManager = des.exportManager
        dxfOptions = exportManager.createDXFSketchExportOptions(outputPath, sketch)
        exportManager.execute(dxfOptions)

        if not os.path.exists(outputPath):
            _ui.messageBox('Export failed. Could not find the saved DXF file.')
            return

        successMessageFunc(outputPath)

    except:
        if _ui:
            _ui.messageBox('Failed during DXF export. Check Text Commands for details.')
        _app.log(traceback.format_exc())
    finally:
        if sketch and sketch.isValid:
            # delete the temp sketch
            sketch.deleteMe()


class SaveFaceCommandExecuteHandler(adsk.core.CommandEventHandler):
    def __init__(self):
        super().__init__()
    def notify(self, args):
        try:
            if _ui.activeSelections.count != 1:
                _ui.messageBox('Please select a single face before running this command.')
                return
            
            selectedFace = _ui.activeSelections.item(0).entity
            if not isinstance(selectedFace, adsk.fusion.BRepFace):
                _ui.messageBox('The selected item is not a face.')
                return
            
            component = selectedFace.body.parentComponent
            defaultFilename = component.name + ".dxf"

            fileDialog = _ui.createFileDialog()
            fileDialog.title = "Save Face as DXF"
            fileDialog.filter = "DXF Files (*.dxf)"
            fileDialog.initialFilename = defaultFilename

            if fileDialog.showSave() == adsk.core.DialogResults.DialogOK:
                outputPath = fileDialog.filename
                
                def DialogSuccess(path):
                    _ui.messageBox(f'DXF file exported to {path}')
                
                ExecuteDxfExport(selectedFace, component, outputPath, DialogSuccess)
            
        except:
            _app.log(traceback.format_exc())

class QuickSaveCommandExecuteHandler(adsk.core.CommandEventHandler):
    def __init__(self):
        super().__init__()
    def notify(self, args):
        try:
            if _ui.activeSelections.count != 1:
                _ui.messageBox('Please select a single face before running this command.')
                return
            
            selectedFace = _ui.activeSelections.item(0).entity
            if not isinstance(selectedFace, adsk.fusion.BRepFace):
                _ui.messageBox('The selected item is not a face.')
                return
            
            component = selectedFace.body.parentComponent
            
            # write the file to temp dir.  Don't need unique names or anything since it'll just get clipboarded (verb?)
            tempDir = os.environ['TEMP']
            uniqueFilename = "saveFace_QuickSave.dxf"
            outputPath = os.path.join(tempDir, uniqueFilename)
            outputPath = os.path.normpath(outputPath)
            
            def QuickSaveSuccess(path):
                CopyFileToClipboard(path)
                
            ExecuteDxfExport(selectedFace, component, outputPath, QuickSaveSuccess)
            
        except:
            _app.log(traceback.format_exc())


class SaveFaceCommandCreatedEventHandler(adsk.core.CommandCreatedEventHandler):
    def __init__(self):
        super().__init__()
    def notify(self, args):
        try:
            command = args.command
            
            commandId = command.parentCommandDefinition.id 
            
            selections = _ui.activeSelections
            isValidSelection = (selections.count == 1 and isinstance(selections.item(0).entity, adsk.fusion.BRepFace))
            command.isEnabled = isValidSelection
            
            if commandId == CommandIdSaveDialog:
                onExecute = SaveFaceCommandExecuteHandler()
            elif commandId == CommandIdQuickSave:
                onExecute = QuickSaveCommandExecuteHandler()
            else:
                return

            command.execute.add(onExecute)
            handlers.append(onExecute)
        except:
            _app.log(traceback.format_exc())

def run(context):
    global _app, _ui
    try:
        _app = adsk.core.Application.get()
        _ui = _app.userInterface
        
        cmdDef1 = _ui.commandDefinitions.addButtonDefinition(
            CommandIdSaveDialog, 
            CommandNameSaveDialog, 
            CommandDescriptionSaveDialog,
            CommandResources
        )
        onCommandCreated1 = SaveFaceCommandCreatedEventHandler()
        cmdDef1.commandCreated.add(onCommandCreated1)
        handlers.append(onCommandCreated1)
        
        cmdDef2 = _ui.commandDefinitions.addButtonDefinition(
            CommandIdQuickSave, 
            CommandNameQuickSave, 
            CommandDescriptionQuickSave,
            CommandResources
        )
        onCommandCreated2 = SaveFaceCommandCreatedEventHandler()
        cmdDef2.commandCreated.add(onCommandCreated2)
        handlers.append(onCommandCreated2)
        
        # find the "utilities" tab.  idk if this is the proper place to put this
        designWorkspace = _ui.workspaces.itemById('FusionSolidEnvironment')
        utilitiesTab = designWorkspace.toolbarTabs.itemById('ToolsTab')

        panel = utilitiesTab.toolbarPanels.itemById(PanelId)
        if not panel:
            panel = utilitiesTab.toolbarPanels.add(PanelId, PanelName)
        
        cmdControl1 = panel.controls.addCommand(cmdDef1)
        cmdControl1.isPromoted = True
        
        panel.controls.addCommand(cmdDef2)
            
    except:
        if _ui:
            _ui.messageBox('Failed to load the add-in. Check Text Commands for details.')
        _app.log(traceback.format_exc())


def stop(context):
    try:
        # remove the buttons
        cmdDef1 = _ui.commandDefinitions.itemById(CommandIdSaveDialog)
        if cmdDef1: cmdDef1.deleteMe()
        
        cmdDef2 = _ui.commandDefinitions.itemById(CommandIdQuickSave)
        if cmdDef2: cmdDef2.deleteMe()
        
        designWorkspace = _ui.workspaces.itemById('FusionSolidEnvironment')
        utilitiesTab = designWorkspace.toolbarTabs.itemById('ToolsTab')
        if utilitiesTab:
            panel = utilitiesTab.toolbarPanels.itemById(PanelId)
            if panel:
                panel.deleteMe()

    except:
        if _app:
            _app.log(traceback.format_exc())