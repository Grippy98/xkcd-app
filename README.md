# XKCD Comic Viewer

Browse and view XKCD comics on your badge. Fetches comics from xkcd.com and displays them with proper aspect ratio on the E-Ink display.

## Features

- Browse XKCD comics (latest and archives)
- Navigate with LEFT/RIGHT arrow keys
- Scroll long comics with UP/DOWN
- Shows comic title and alt text
- Caches comics for fast re-viewing
- Automatic image conversion for E-Ink display
- Full 400x280 display resolution

## Usage

1. Launch XKCD from the Apps menu
2. Wait for the latest comic to load
3. Use arrow keys to navigate:
   - **LEFT**: Previous comic
   - **RIGHT**: Next comic
   - **UP/DOWN**: Scroll image
   - **ESC**: Exit

## Requirements

- Network connection (for fetching comics)
- curl (pre-installed on most systems)
- img2bin tool (included with badge launcher)

## How It Works

1. Fetches comic metadata from xkcd.com API
2. Downloads comic image
3. Converts to binary format using img2bin with dithering
4. Displays on E-Ink screen with proper aspect ratio
5. Caches converted images in /tmp for the session

## Technical Details

- Uses xkcd.com JSON API for metadata
- Images converted to 400x280 L8 grayscale
- Floyd-Steinberg dithering for E-Ink display
- Maintains aspect ratio with 'contain' mode
- Automatic cache cleanup on exit

## Credits

- Comics from [xkcd.com](https://xkcd.com) by Randall Munroe
- Licensed under [CC BY-NC 2.5](https://creativecommons.org/licenses/by-nc/2.5/)

## License

MIT License - See LICENSE file for details

Note: XKCD comics themselves are licensed under CC BY-NC 2.5 by Randall Munroe.
