# Save Face as DXF

This Fusion add-in allows you to quickly export a selected face as a DXF file.  This was a feature in AutoDesk Inventor, but there isn't a simple way of doing this in Fusion.

## Why?

Laser cutting tools like LightBurn import SVG files.  I like to design my laser cut stuff in 3D space with Fusion, so this provides a simple CAD -> Laser workflow.

Other scripts/add-ins are capable of this as well, but I just wanted something simple that I can one-click export with.

## Usage

1. Click on a face;
2. Click the `Save Face as DXF` button (on the Utilities page);
3. Save it somewhere;

OR (Windows only for now):

1. Click on a face;
2. Click the `Copy DXF` button;
3. Paste it in lightburn, or explorer;

File names are by default set to `{component_name}.dxf`.

## Installation

1. Clone this repo, or hit `Download as ZIP` and extract it somewhere on your computer;
2. In Fusion, go to the `Utilities` Menu, `Add-Ins`, `Scripts and Add-Ins...` (or press `SHIFT S`);
3. Press the `+` button, and select `Script or add-in from device`;
4. Select the folder you extracted this repo to;
5. Make sure `Run` is toggled, and `Run on Startup` is checked;


## Contributing

Looking for input on how to do the clipboard bit on Macos.  I don't have a mac to test this on.