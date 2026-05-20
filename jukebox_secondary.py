import os
os.environ['PYGAME_HIDE_SUPPORT_PROMPT'] = '1'
import vlc
import pygame
import time
import json

# -----------------------------
# CONFIG
# -----------------------------
VIDEO_DIR   = "/media/jukebox/JUKEBOX/videos"
SEC_WIDTH   = 640
SEC_HEIGHT  = 480
TOKEN_IMAGE = "/media/jukebox/JUKEBOX/insert_token.png"
IDLE_IMAGE  = "/media/jukebox/JUKEBOX/make_selection.png"
STATE_FILE  = "/tmp/jukebox_state.json"
FADE_STEPS  = 100
# -----------------------------

vlc_instance = vlc.Instance("--quiet", "--codec=avcodec,none", "--mouse-hide-timeout=0")
player = None
last_state = None
last_file  = None

# -----------------------------
# PYGAME SETUP
# -----------------------------
def get_secondary_position():
    """Find position of secondary display from xrandr output."""
    try:
        import subprocess
        result = subprocess.run(['xrandr'], capture_output=True, text=True)
        lines = result.stdout.split('\n')
        primary_found = False
        for line in lines:
            if ' connected' in line:
                if not primary_found:
                    primary_found = True
                    continue
                # Second connected display — extract position
                import re
                match = re.search(r'(\d+)x(\d+)\+(\d+)\+(\d+)', line)
                if match:
                    x, y = int(match.group(3)), int(match.group(4))
                    print(f"Secondary display found at {x},{y}")
                    return x, y
    except Exception as e:
        print(f"Could not detect secondary display: {e}")
    return None, None

pygame.init()
pygame.mouse.set_visible(False)
os.environ['SDL_VIDEO_WINDOW_POS'] = '2333,659'
screen = pygame.display.set_mode((SEC_WIDTH, SEC_HEIGHT), pygame.NOFRAME)
pygame.display.set_caption("AfterDark Secondary")
wm_info = pygame.display.get_wm_info()
pygame.display.set_caption("AfterDark Secondary")
wm_info = pygame.display.get_wm_info()

def load_surface(path, w, h):
    if os.path.exists(path):
        return pygame.transform.scale(pygame.image.load(path), (w, h))
    surf = pygame.Surface((w, h))
    surf.fill((0, 0, 0))
    return surf

token_surface = load_surface(TOKEN_IMAGE, SEC_WIDTH, SEC_HEIGHT)
idle_surface  = load_surface(IDLE_IMAGE,  SEC_WIDTH, SEC_HEIGHT)

def show_token():
    screen.blit(token_surface, (0, 0))
    pygame.display.flip()

def show_idle():
    screen.blit(idle_surface, (0, 0))
    pygame.display.flip()

def _set_video_level(p, frac):
    if p:
        p.video_set_adjust_float(vlc.VideoAdjustOption.Brightness, frac)
        p.video_set_adjust_float(vlc.VideoAdjustOption.Contrast,   frac)
        p.video_set_adjust_float(vlc.VideoAdjustOption.Saturation, frac)
        p.audio_set_volume(0)  # no audio on secondary screen

def read_state():
    try:
        with open(STATE_FILE, 'r') as f:
            return json.load(f)
    except Exception:
        return {"state": "token", "file": ""}

# Show initial screen
show_token()

# -----------------------------
# MAIN LOOP
# -----------------------------
print("Secondary display running...")

running = True
while running:
    pygame.mouse.set_visible(False)

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
            break

    data      = read_state()
    new_state = data.get("state", "token")
    new_file  = data.get("file", "")
    fade      = data.get("fade", 1.0)

    if new_state != last_state or new_file != last_file:
        if new_state == "token":
            if player:
                player.stop()
                player = None
            show_token()

        elif new_state == "idle":
            if player:
                player.stop()
                player = None
            show_idle()

        elif new_state == "playing" and new_file and new_file != last_file:
            path = os.path.join(VIDEO_DIR, new_file)
            if os.path.exists(path):
                if player:
                    player.stop()
                media  = vlc_instance.media_new(path)
                player = vlc_instance.media_player_new()
                player.set_media(media)
                player.set_xwindow(wm_info["window"])
                player.video_set_adjust_int(vlc.VideoAdjustOption.Enable, 1)
                _set_video_level(player, 1.0)
                player.audio_set_volume(0)
                player.video_set_aspect_ratio(f"{SEC_WIDTH}:{SEC_HEIGHT}")
                player.video_set_scale(0)
                player.play()

        last_state = new_state
        last_file  = new_file

    # Always sync fade level every loop
    if player and player.is_playing():
        _set_video_level(player, fade)

    # Sync fade level with main by checking if main stopped
    if player and player.get_state() == vlc.State.Ended:
        player.stop()
        player = None
        show_token()
        last_state = "token"

    time.sleep(0.1)

pygame.quit()
