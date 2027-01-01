#!/usr/bin/env python3
"""
Classroom Energy Saver - Laptop Simulator for Mentor Demonstration
Run with: python simulation_demo.py
"""

import sys
import time

# System Configuration
FAN_WATTS = 75.0
LIGHT_WATTS = 100.0
TARIFF_PER_KWH = 0.15
VACANCY_TIMEOUT_SEC = 300  # 5 minutes
PIR_WINDOW_SEC = 60

# Simulation State
person_count = 0
last_motion_time = 0
vacant_since = 0
was_occupied = False
sim_time_sec = 0

ldr_value = 1000  # < 2000 is bright, > 2000 is dark
is_dark = False
mode = "AUTO"     # AUTO, FORCE_ON, FORCE_OFF

kwh_saved_total = 0.0
hours_off_vacant = 0.0
event_log = "System Initialized"

def update_ldr(new_val):
    global ldr_value, is_dark
    ldr_value = new_val
    threshold = 2000
    hysteresis = 200
    if is_dark:
        if ldr_value < (threshold - hysteresis):
            is_dark = False
    else:
        if ldr_value > (threshold + hysteresis):
            is_dark = True

def get_occupancy():
    global sim_time_sec, last_motion_time
    pir_active = (sim_time_sec - last_motion_time) <= PIR_WINDOW_SEC
    return (person_count > 0) or pir_active

def get_relays():
    global mode, is_dark, sim_time_sec, vacant_since, was_occupied
    occupied = get_occupancy()
    
    if occupied:
        if not was_occupied:
            was_occupied = True
            vacant_since = 0
        fan = True
        light = is_dark
    else:
        if was_occupied:
            was_occupied = False
            vacant_since = sim_time_sec
        
        if vacant_since > 0 and (sim_time_sec - vacant_since) >= VACANCY_TIMEOUT_SEC:
            fan = False
            light = False
        else:
            # Before timeout expires
            fan = True
            light = is_dark

    if mode == "FORCE_ON":
        fan = True
        light = True
    elif mode == "FORCE_OFF":
        fan = False
        light = False

    return fan, light

def advance_time(seconds):
    global sim_time_sec, kwh_saved_total, hours_off_vacant
    fan, light = get_relays()
    occupied = get_occupancy()
    
    hours = seconds / 3600.0
    sim_time_sec += seconds

    if not occupied:
        kwh_delta = 0.0
        if not fan:
            kwh_delta += (FAN_WATTS * hours) / 1000.0
            hours_off_vacant += hours
        if not light:
            kwh_delta += (LIGHT_WATTS * hours) / 1000.0
            hours_off_vacant += hours
        kwh_saved_total += kwh_delta

def print_status():
    global person_count, mode, sim_time_sec, kwh_saved_total, hours_off_vacant
    occupied = get_occupancy()
    fan, light = get_relays()
    cost_saved = kwh_saved_total * TARIFF_PER_KWH

    print("\n" + "="*50)
    print(f" [SIMULATION DASHBOARD] Time Elapsed: {sim_time_sec // 60}m {sim_time_sec % 60}s")
    print("="*50)
    print(f"  People Count    : {person_count}")
    print(f"  PIR Motion Active: {'YES' if get_occupancy() else 'NO'}")
    print(f"  Room Occupied   : {'YES (Occupied)' if occupied else 'NO (Vacant)'}")
    print(f"  System Mode     : {mode}")
    print(f"  LDR Reading     : {ldr_value} ({'DARK -> Lights allowed' if is_dark else 'BRIGHT -> Lights off'})")
    print(f"  --- RELAYS ---")
    print(f"  DC Fan          : {'[ ON ]' if fan else '[ OFF ]'}")
    print(f"  LED Strip Light : {'[ ON ]' if light else '[ OFF ]'}")
    print(f"  --- ENERGY SAVINGS ---")
    print(f"  Hours Vacant Off: {hours_off_vacant:.2f} hrs")
    print(f"  kWh Saved       : {kwh_saved_total:.4f} kWh")
    print(f"  Cost Saved      : ${cost_saved:.2f}")
    print(f"  Last Event      : {event_log}")
    print("="*50 + "\n")

def main():
    global person_count, last_motion_time, mode, event_log
    print("--------------------------------------------------")
    print("  CLASSROOM ENERGY SAVER - LAPTOP SIMULATOR DEMO")
    print("--------------------------------------------------")
    print("Commands:")
    print("  enter        - Simulate person entering (count++, fan ON)")
    print("  exit         - Simulate person exiting (count--)")
    print("  motion       - Simulate PIR motion detected")
    print("  dark         - Simulate dark room (enables lights in AUTO)")
    print("  bright       - Simulate bright daylight (turns lights OFF)")
    print("  tick <time>  - Advance time (e.g. tick 5m, tick 30s, tick 1h)")
    print("  mode <m>     - Set mode (AUTO, FORCE_ON, FORCE_OFF)")
    print("  status       - Show dashboard status")
    print("  help         - Show command list")
    print("  quit         - Exit simulator")
    print("--------------------------------------------------\n")

    print_status()

    while True:
        try:
            line = input("EnergySaver> ").strip().lower()
        except (KeyboardInterrupt, EOFError):
            print("\nExiting simulator.")
            break

        if not line:
            continue

        parts = line.split()
        cmd = parts[0]

        if cmd == "quit" or cmd == "exit_prog":
            print("Exiting simulator. Good luck with your mentor demo!")
            break
        elif cmd == "enter":
            person_count += 1
            event_log = "Person entered room via IR beams"
            print(" -> [EVENT] Person entered. Count =", person_count)
            print_status()
        elif cmd == "exit":
            if person_count > 0:
                person_count -= 1
            event_log = "Person exited room via IR beams"
            print(" -> [EVENT] Person exited. Count =", person_count)
            print_status()
        elif cmd == "motion":
            last_motion_time = sim_time_sec
            event_log = "PIR motion detected"
            print(" -> [EVENT] PIR Motion detected!")
            print_status()
        elif cmd == "dark":
            update_ldr(2500)
            event_log = "Room became dark"
            print(" -> [EVENT] Room is now DARK (LDR = 2500)")
            print_status()
        elif cmd == "bright":
            update_ldr(1000)
            event_log = "Room became bright (daylight)"
            print(" -> [EVENT] Room is now BRIGHT (LDR = 1000)")
            print_status()
        elif cmd == "tick":
            if len(parts) < 2:
                print("Usage: tick <duration> e.g. tick 5m, tick 30s, tick 1h")
                continue
            arg = parts[1]
            secs = 0
            try:
                if arg.endswith("s"):
                    secs = int(arg[:-1])
                elif arg.endswith("m"):
                    secs = int(arg[:-1]) * 60
                elif arg.endswith("h"):
                    secs = int(arg[:-1]) * 3600
                else:
                    secs = int(arg)
            except ValueError:
                print("Invalid time format. Use e.g. 30s, 5m, 1h")
                continue
            
            advance_time(secs)
            event_log = f"Advanced time by {arg}"
            print(f" -> [TIME] Advanced simulation by {arg}.")
            print_status()
        elif cmd == "mode":
            if len(parts) < 2:
                print("Usage: mode auto | on | off")
                continue
            m = parts[1]
            if m == "auto":
                mode = "AUTO"
            elif m == "on":
                mode = "FORCE_ON"
            elif m == "off":
                mode = "FORCE_OFF"
            else:
                print("Unknown mode. Use: auto, on, off")
                continue
            event_log = f"Mode changed to {mode}"
            print(f" -> [MODE] System mode set to {mode}")
            print_status()
        elif cmd == "status":
            print_status()
        elif cmd == "help":
            main()
        else:
            print("Unknown command. Type 'help' for available commands.")

if __name__ == "__main__":
    main()
