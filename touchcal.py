from Xlib import display
import pygame
import threading
from evdev import InputDevice, ecodes
import numpy as np

DEVICE = "/dev/input/touch0"
SCREEN_W = 480
SCREEN_H = 320
CRNR = 60

targets = [
    (CRNR, CRNR),
    (SCREEN_W-CRNR,CRNR),
    (SCREEN_W-CRNR,SCREEN_H-CRNR),
    (CRNR,SCREEN_H-CRNR),
    (SCREEN_W//2,SCREEN_H//2)
]

touch = None

try:
    dev = InputDevice(DEVICE)
except Exception as e:
    print(f"Device error: {e}")
    exit(-1)

d = display.Display()
root = d.screen().root

def get_pointer():

    data = root.query_pointer()

    x = data.root_x
    y = data.root_y

    return (x,y)

def read_touch():
    global touch
    dev = InputDevice(DEVICE)
    x=y=None

    for e in dev.read_loop():

        if e.type == ecodes.EV_ABS:
            if e.code == ecodes.ABS_X:
                x=e.value
            if e.code == ecodes.ABS_Y:
                y=e.value

        if e.type==ecodes.EV_KEY and e.code==ecodes.BTN_TOUCH and e.value==1:
            if x is not None and y is not None:
                touch=(x,y)

threading.Thread(target=read_touch,daemon=True).start()

pygame.init()
screen = pygame.display.set_mode((SCREEN_W,SCREEN_H), pygame.FULLSCREEN)
font = pygame.font.SysFont(None,28)

def draw_target(x,y,text):

    screen.fill((0,0,0))

    pygame.draw.line(screen,(255,255,255),(x-20,y),(x+20,y),2)
    pygame.draw.line(screen,(255,255,255),(x,y-20),(x,y+20),2)

    label=font.render(text,True,(255,255,255))
    screen.blit(label,(10,10))

    pygame.display.flip()

def flush_events():
    while True:
        try:
            dev.read()
        except BlockingIOError:
            break

def wait_touch():

    x = y = None
    touching = False

    #flush_events()
    #print("Flushed")

    while True:

        try:
            e = dev.read_one()
        except BlockingIOError:
            continue

        if e is None:
            pygame.time.wait(5)
            continue

        if e.type == ecodes.EV_ABS:
            if e.code == ecodes.ABS_X:
                x = e.value
            if e.code == ecodes.ABS_Y:
                y = e.value

        if e.type == ecodes.EV_KEY and e.code == ecodes.BTN_TOUCH:

            if e.value == 1:
                touching = True

            elif e.value == 0 and touching:
                if x is not None and y is not None:
                    return (x,y)

# -----------------------------
# PASS 1
# -----------------------------

round1=[]

for i,(tx,ty) in enumerate(targets):
    #print(f"{i}: {tx}, {ty}")
    draw_target(tx,ty,f"Pass 1: touch target {i+1}")
    raw=wait_touch()
    #screen_pos = pygame.mouse.get_pos()
    screen_pos = get_pointer()
    print(targets[i],": ","round1 raw:",raw," screen:",screen_pos)

    round1.append((raw,screen_pos))

# -----------------------------
# PASS 2
# -----------------------------

round2=[]

for i,((rx,ry),(sx,sy)) in enumerate(round1):

    draw_target(sx,sy,f"Pass 2: touch target {i+1}")
    raw=wait_touch()

    print("round2 raw:",raw)
    round2.append(raw)

pygame.quit()

# -----------------------------
# CALCULATE CORRECTION
# -----------------------------

xsrc1=np.array([p[0] for p in targets])
ysrc1=np.array([p[1] for p in targets])

xraw1=np.array([p[0][0] for p in round1])
yraw1=np.array([p[0][1] for p in round1])

xsrc2=np.array([p[1][0] for p in round1])
xsrc2=np.array([p[1][1] for p in round1])

xraw2=np.array([p[0] for p in round2])
yraw2=np.array([p[1] for p in round2])

rx1=xraw1
ry1=yraw1
rx2=xraw2
ry2=yraw2

A=np.vstack([rx2,np.ones(len(rx2))]).T
ax,bx=np.linalg.lstsq(A,rx1,rcond=None)[0]

A=np.vstack([ry2,np.ones(len(ry2))]).T
ay,by=np.linalg.lstsq(A,ry1,rcond=None)[0]

print("\nCalibration result:")
print("X correction: raw_corrected = %.6f*x + %.3f"%(ax,bx))
print("Y correction: raw_corrected = %.6f*x + %.3f"%(ay,by))

print("\nSuggested evsieve mapping:")
if int(bx) < 0:
    xsig="-"
else:
    xsig="+"

if int(by) < 0:
    ysig="-"
else:
    ysig="+"

print("Put the following line in /etc/udev/rules.d/99-touccreen.rules")
print(f"ENV{{ID_INPUT_TOUCHSCREEN}}==\"1\", ENV{{LIBINPUT_CALIBRATION_MATRIX}}=\"{ax:.2f} 0 {bx/4095.0:.2f} 0 {ay:.2f} {by/4095.0:.2f} 0 0 1\"")
print("\nThen run:")
print("sudo udevadm control --reload-rules && sudo udevadm trigger")
print("Check setting:")
print(f"sudo udevadm info {DEVICE}")

