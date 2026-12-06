# NIGHT CITY V8 - turbo

A big walkable 3D city at night, drawn as a bright dot grid. 864 m x 864 m, glass towers, the Grand Noel Hotel,
Christmas Square, shopfronts, traffic, ~1,900 pedestrians, snow, wet reflective streets, your song.

New in V8: compiled "turbo" renderer (about 3x faster and uses all CPU cores), detail up to 480x270 dots,
automatic detail that adapts to your PC, wet-road reflections of lights, cars and buildings, window ledges,
cornices and flickering TV windows.

## Start (opens its own window, no terminal)
- Double-click **PLAY_CITY.pyw**, or **START_CITY.bat** (first run installs pygame-ce, numpy and numba).
- The very first start compiles the turbo renderer once (20-40 seconds, a message is shown). After that it starts fast.

## From a terminal
    cd "C:\Users\YOU\Downloads\CHRISTMAS_CITY_V8\CHRISTMAS_CITY_V8"
    py -m pip install pygame-ce numpy numba
    py city_v8.py

If numba cannot be installed the game still runs in "compat" mode (slower, same look). The bottom bar shows turbo or compat.

Options:
    --fullscreen      start full screen (or press F)
    --size 1920x1080  window size
    --cols 480        fixed detail 480x270 dots (also 200, 240, 300, 360, 420)
    (default)         automatic: raises or lowers detail to keep the picture smooth
    --glow            soft bloom
    --no-turbo        force the slower renderer
    --no-music

## Controls
W A S D / arrows walk and turn | Mouse look 360 | Shift run | TAB map (small / big / off)
Click on big map = teleport | M music | + - volume | X mute | G glow | F full screen | H help | P pause
Esc frees the mouse, Esc again quits. Errors show in a message box and are saved to city_error.log.
