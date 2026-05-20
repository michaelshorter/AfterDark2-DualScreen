#!/bin/bash
export DISPLAY=:0
export XAUTHORITY=/home/jukebox/.Xauthority

# Kill any existing jukebox processes
sudo killall python3 2>/dev/null
sudo killall python 2>/dev/null
sleep 1

# Hide the cursor
sleep 2
unclutter -idle 0 -root &

# Wait for USB drive
echo "Waiting for USB drive..."
while [ ! -d "/media/jukebox/JUKEBOX/videos" ]; do
    sleep 1
done
echo "USB drive found, starting jukebox..."

source /home/jukebox/jukebox-env/bin/activate

# Start secondary first so it doesn't steal focus from main
python /home/jukebox/AfterDark2_DualScreen_v2/jukebox_secondary.py &
SECONDARY_PID=$!
sleep 3

# Start main script - this takes focus on the primary display
python /home/jukebox/AfterDark2_DualScreen_v2/jukebox_main.py &
MAIN_PID=$!

# Wait for main to finish
wait $MAIN_PID

# When main exits, kill secondary too
kill $SECONDARY_PID 2>/dev/null