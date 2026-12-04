import argparse
import time

import pigpio

# Run in a terminal with:  python3 esc_slow_clean.py
# For a bidirectional ESC: python3 esc_slow_clean.py --bidir
# Commands: u = faster, d = slower, s = stop, q = quit

ESC_GPIO = 18
STEP_US = 10          # size of each u/d nudge
MAX_OFFSET_US = 150   # speed cap: never go more than this far from neutral


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bidir", action="store_true",
                    help="ESC is bidirectional (neutral = 1500 us)")
    args = ap.parse_args()

    neutral = 1500 if args.bidir else 1000
    low = neutral - MAX_OFFSET_US if args.bidir else neutral
    high = neutral + MAX_OFFSET_US

    pi = pigpio.pi()
    if not pi.connected:
        raise RuntimeError("pigpio daemon not running. Run 'sudo pigpiod' first.")

    current = neutral

    def send(us):
        nonlocal current
        current = max(low, min(high, us))
        pi.set_servo_pulsewidth(ESC_GPIO, current)
        print(f"  pulse = {current} us (offset {current - neutral:+d})")

    try:
        print(f"Arming at neutral = {neutral} us ...")
        send(neutral)
        time.sleep(3)
        print("Ready. Commands: u (faster), d (slower), s (stop), q (quit)")

        while True:
            cmd = input("> ").strip().lower()
            if cmd == "u":
                send(current + STEP_US)
            elif cmd == "d":
                send(current - STEP_US)
            elif cmd == "s":
                send(neutral)
            elif cmd == "q":
                break
            else:
                print("  use u, d, s or q")

    except (KeyboardInterrupt, EOFError):
        print("\nInterrupted.")

    finally:
        # Go to neutral and keep sending it; don't cut the signal.
        pi.set_servo_pulsewidth(ESC_GPIO, neutral)
        time.sleep(0.5)
        print(f"Holding neutral ({neutral} us). Disconnect ESC power to fully shut off.")
        pi.stop()


if __name__ == "__main__":
    main()
