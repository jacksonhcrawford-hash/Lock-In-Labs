import csv
import math
import os
import threading
import time
import pygame

# Save CSV logs in the exact same folder as this script (your Desktop)
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))

# ==============================================================================
# 1. SWAPPABLE DATA ARRAY (Replace this array with live data next semester)
# ==============================================================================
SAMPLE_COUNT = 200
waveform_array = [math.sin(2 * math.pi * i / 50) for i in range(SAMPLE_COUNT)]

data_lock = threading.Lock()
shared_buffer = list(waveform_array)
running = True

fps_logs = []
broadcast_logs = []
menu_logs = []

# ==============================================================================
# 2. REQUIREMENT 2: 50 ms (+/- 5 ms) BROADCAST THREAD
# ==============================================================================
def broadcast_worker():
    global shared_buffer
    packet_id = 0
    interval = 0.050
    next_tick = time.perf_counter()
    last_receive_time = None

    while running:
        now = time.perf_counter()
        if now >= next_tick:
            send_time = time.perf_counter()
            packet_id += 1
            shifted = waveform_array[packet_id % SAMPLE_COUNT:] + waveform_array[:packet_id % SAMPLE_COUNT]

            with data_lock:
                shared_buffer = shifted

            receive_time = time.perf_counter()

            if last_receive_time is not None:
                delta_ms = (receive_time - last_receive_time) * 1000.0
                compliant = "PASS" if 45.0 <= delta_ms <= 55.0 else "FAIL"
                broadcast_logs.append([
                    packet_id,
                    round(send_time * 1000, 3),
                    round(receive_time * 1000, 3),
                    round(delta_ms, 3),
                    compliant
                ])
            last_receive_time = receive_time
            next_tick += interval
        else:
            time.sleep(0.001)

# ==============================================================================
# 3. CSV / EXCEL EXPORT HELPER
# ==============================================================================
def export_logs_to_excel_csv():
    with open(os.path.join(SCRIPT_DIR, "req1_fps_log.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Elapsed_Time_s", "Measured_FPS", "Compliant_GE_28FPS"])
        writer.writerows(fps_logs)

    with open(os.path.join(SCRIPT_DIR, "req2_broadcast_50ms_log.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Packet_ID", "Send_Timestamp_ms", "Receive_Timestamp_ms", "Delta_ms", "Compliant_45_to_55ms"])
        writer.writerows(broadcast_logs)

    with open(os.path.join(SCRIPT_DIR, "req3_menu_response_log.csv"), "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["Trial_Num", "Button_Pressed", "Input_Timestamp_ms", "Redraw_Timestamp_ms", "Response_Time_s", "Compliant_LE_0_5s"])
        writer.writerows(menu_logs)

    print("\n[SAVED] Exported all 3 CSV logs to:", SCRIPT_DIR)

# ==============================================================================
# 4. MAIN UI & RENDER LOOP (REQUIREMENTS 1 & 3)
# ==============================================================================
pygame.init()

WIDTH, HEIGHT = 800, 480
screen = pygame.display.set_mode((WIDTH, HEIGHT))
pygame.display.set_caption("PDM Subsystem - Demo Day Verification")

font_title = pygame.font.SysFont("Arial", 22, bold=True)
font_text = pygame.font.SysFont("Arial", 18)
font_small = pygame.font.SysFont("Arial", 15)

current_screen = "MONITOR"
rectifier_active = False
wind_speed = 12.5
trial_counter = 0

btn_monitor = pygame.Rect(30, 410, 210, 50)
btn_control = pygame.Rect(260, 410, 210, 50)
btn_rectifier = pygame.Rect(490, 410, 280, 50)

t_broadcast = threading.Thread(target=broadcast_worker, daemon=True)
t_broadcast.start()

clock = pygame.time.Clock()
start_time = time.perf_counter()
last_fps_print = start_time

while running:
    pending_button_press = None
    button_label = ""

    for event in pygame.event.get():
        if event.type == pygame.QUIT:
            running = False
        elif event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
            running = False
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            pos = event.pos
            if btn_monitor.collidepoint(pos):
                pending_button_press = time.perf_counter()
                button_label = "Monitoring View"
                current_screen = "MONITOR"
            elif btn_control.collidepoint(pos):
                pending_button_press = time.perf_counter()
                button_label = "Control Menu"
                current_screen = "CONTROL"
            elif btn_rectifier.collidepoint(pos):
                pending_button_press = time.perf_counter()
                button_label = "Toggle Rectifier"
                rectifier_active = not rectifier_active

    screen.fill((245, 247, 250))

    pygame.draw.rect(screen, (30, 41, 59), (0, 0, WIDTH, 50))
    mode_text = f"Mode: Simulated Renewable Generation | View: {current_screen}"
    screen.blit(font_title.render(mode_text, True, (255, 255, 255)), (20, 12))

    if current_screen == "MONITOR":
        pygame.draw.rect(screen, (255, 255, 255), (30, 70, 240, 310), border_radius=8)
        pygame.draw.rect(screen, (200, 200, 200), (30, 70, 240, 310), 2, border_radius=8)
        screen.blit(font_title.render("TURBINE STATUS", True, (15, 23, 42)), (50, 90))
        screen.blit(font_text.render(f"Wind Speed: {wind_speed} m/s", True, (51, 65, 85)), (50, 145))
        screen.blit(font_text.render("Turbine: 1,200 RPM", True, (51, 65, 85)), (50, 185))
        rect_status = "ON (DC Output)" if rectifier_active else "OFF (Raw AC)"
        screen.blit(font_text.render(f"Rectifier: {rect_status}", True, (22, 163, 74) if rectifier_active else (220, 38, 38)), (50, 225))

        graph_rect = pygame.Rect(290, 70, 480, 310)
        pygame.draw.rect(screen, (255, 255, 255), graph_rect, border_radius=8)
        pygame.draw.rect(screen, (200, 200, 200), graph_rect, 2, border_radius=8)
        screen.blit(font_title.render("LIVE GENERATOR WAVEFORM", True, (15, 23, 42)), (310, 90))

        mid_y = 240
        pygame.draw.line(screen, (148, 163, 184), (320, mid_y), (740, mid_y), 2)
        pygame.draw.line(screen, (148, 163, 184), (320, 130), (320, 350), 2)

        with data_lock:
            local_wave = list(shared_buffer)

        points = []
        for idx, val in enumerate(local_wave):
            x = 320 + int((idx / SAMPLE_COUNT) * 420)
            if rectifier_active and idx > SAMPLE_COUNT // 2:
                y = mid_y - 75
            else:
                y = mid_y - int(val * 85)
            points.append((x, y))

        if len(points) > 1:
            pygame.draw.lines(screen, (37, 99, 235), False, points, 3)

    else:
        pygame.draw.rect(screen, (255, 255, 255), (30, 70, 740, 310), border_radius=8)
        pygame.draw.rect(screen, (200, 200, 200), (30, 70, 740, 310), 2, border_radius=8)
        screen.blit(font_title.render("SYSTEM CONTROL & SIMULATION MENU", True, (15, 23, 42)), (50, 90))
        screen.blit(font_text.render("1. Wind Turbine Module: [ ACTIVE ]", True, (22, 163, 74)), (50, 145))
        screen.blit(font_text.render(f"2. Simulated Wind Speed: {wind_speed} m/s", True, (51, 65, 85)), (50, 190))
        screen.blit(font_text.render("3. Solar Panel Input Mode: ( • ) Reactive Light Sensor   (   ) Programmed Cycle", True, (51, 65, 85)), (50, 235))
        screen.blit(font_small.render("Press buttons below to record menu response timestamps (Req 3).", True, (100, 116, 139)), (50, 310))

    pygame.draw.rect(screen, (37, 99, 235) if current_screen == "MONITOR" else (100, 116, 139), btn_monitor, border_radius=6)
    screen.blit(font_text.render("Monitoring View", True, (255, 255, 255)), (btn_monitor.x + 35, btn_monitor.y + 14))

    pygame.draw.rect(screen, (37, 99, 235) if current_screen == "CONTROL" else (100, 116, 139), btn_control, border_radius=6)
    screen.blit(font_text.render("Control Menu", True, (255, 255, 255)), (btn_control.x + 45, btn_control.y + 14))

    pygame.draw.rect(screen, (22, 163, 74) if rectifier_active else (217, 119, 6), btn_rectifier, border_radius=6)
    screen.blit(font_text.render("Toggle Rectifier Stage", True, (255, 255, 255)), (btn_rectifier.x + 48, btn_rectifier.y + 14))

    pygame.display.flip()

    if pending_button_press is not None:
        redraw_done = time.perf_counter()
        response_sec = redraw_done - pending_button_press
        trial_counter += 1
        status = "PASS" if response_sec <= 0.5 else "FAIL"
        print(f"[REQ 3 - Trial {trial_counter}] {button_label} | Response: {response_sec:.4f} s ({status})")
        menu_logs.append([
            trial_counter,
            button_label,
            round(pending_button_press * 1000, 3),
            round(redraw_done * 1000, 3),
            round(response_sec, 4),
            status
        ])

    clock.tick(60)
    now = time.perf_counter()
    if now - last_fps_print >= 1.0:
        current_fps = clock.get_fps()
        elapsed = round(now - start_time, 1)
        fps_pass = "PASS" if current_fps >= 28.0 else "FAIL"
        print(f"[REQ 1 - {elapsed}s] Active Frame Rate: {current_fps:.2f} FPS ({fps_pass})")
        fps_logs.append([elapsed, round(current_fps, 2), fps_pass])
        last_fps_print = now

export_logs_to_excel_csv()
pygame.quit()
