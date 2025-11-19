import sys
import subprocess

# clipboard helper code
# this is all a pain in the ass because we want to copy the file "object", not the actual file contents.  That way it can be pasted in explorer, or pasted directly in Lightburn
# TODO: import OSX support

# two different versions, v1 uses powershell to use .NET clipboard APIs
# simpler, but slow as shit to spawn the subprocess and a bit obsurd, Microsoft why do clipboard APIs suck?
def CopyFileToClipboardWin1(filePath, outMessage):
    def logMsg(msg):
        outMessage.append(msg)

    PowerShellCommand = f"""
    Add-Type -AssemblyName System.Windows.Forms;
    $Path='{filePath}';
    $List=(New-Object System.Collections.Specialized.StringCollection);
    $List.Add($Path);
    [System.Windows.Forms.Clipboard]::SetFileDropList($List)
    """
    
    try:
        subprocess.run(["powershell.exe", "-Command", PowerShellCommand], check=True, capture_output=True, text=True)
        logMsg(f'DXF file path copied to clipboard:\n{filePath}')
        return True
        
    except subprocess.CalledProcessError as e:
        logMsg('Error: PowerShell command failed.', 'Copy Failed')
    except FileNotFoundError:
        logMsg('Error: powershell.exe not found. Check system PATH.', 'Copy Failed')
    return False
    
# Version 2 uses ctypes to call SetClipboardData directly with the DROPFILES obj
def CopyFileToClipboardWin2(filePath, outMessage):
    import ctypes

    CF_HDROP = 15
    GMEM_MOVEABLE = 0x0002
    GMEM_ZEROINIT = 0x0040
    ALLOC_FLAGS = GMEM_MOVEABLE | GMEM_ZEROINIT

    kernel32 = ctypes.windll.kernel32
    user32 = ctypes.windll.user32

    # prob not needed anymore after debugging 
    kernel32.GlobalAlloc.restype = ctypes.c_void_p
    kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalFree.restype = ctypes.c_int
    user32.OpenClipboard.restype = ctypes.c_int
    user32.SetClipboardData.restype = ctypes.c_void_p
    user32.CloseClipboard.restype = ctypes.c_int

    class DROPFILES(ctypes.Structure):
        _pack_ = 1
        _fields_ = [
            ("pFiles", ctypes.c_ulong),
            ("pt", ctypes.c_long * 2),
            ("fNC", ctypes.c_int),
            ("fWide", ctypes.c_int),
        ]

    def logMsg(msg):
        outMessage.append(msg)

    # format path in proper wstring
    filePath = filePath.replace("/", "\\")
    combinedPath = filePath + "\0\0"
    pathBytes = combinedPath.encode('utf-16le')

    dfSize = ctypes.sizeof(DROPFILES)
    dataSize = dfSize + len(pathBytes)

    # alloc
    hGlobal = kernel32.GlobalAlloc(ALLOC_FLAGS, dataSize)
    if not hGlobal:
        logMsg(f"GlobalAlloc failed with error {ctypes.GetLastError()}.")
        return False

    # lock
    pGlobal = kernel32.GlobalLock(ctypes.c_void_p(hGlobal))
    if not pGlobal:
        logMsg(f"GlobalLock failed with error {ctypes.GetLastError()}.")
        kernel32.GlobalFree(hGlobal)
        return False

    try:
        # pop struct
        dropfiles = DROPFILES()
        dropfiles.pFiles = ctypes.sizeof(DROPFILES)
        dropfiles.pt = (0, 0)
        dropfiles.fNC = 0
        dropfiles.fWide = 1

        # copy string
        ctypes.memmove(pGlobal, ctypes.byref(dropfiles), dfSize)
        ctypes.memmove(pGlobal + dfSize, pathBytes, len(pathBytes))
    finally:
        kernel32.GlobalUnlock(ctypes.c_void_p(hGlobal))

    if not user32.OpenClipboard(0):
        logMsg(f"OpenClipboard failed with error {ctypes.GetLastError()}.")
        kernel32.GlobalFree(hGlobal)
        return False

    try:
        user32.EmptyClipboard()
        # set clipboard data to this struct
        if not user32.SetClipboardData(CF_HDROP, ctypes.c_void_p(hGlobal)):
            logMsg(f"SetClipboardData failed with error {ctypes.GetLastError()}.")
            kernel32.GlobalFree(hGlobal)
            return False
    finally:
        user32.CloseClipboard()
    return True