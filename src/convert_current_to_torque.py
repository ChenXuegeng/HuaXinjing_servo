#!/usr/bin/env python3
"""
Read servo current and convert to torque.

Usage examples:
python convert_current_to_torque.py --port /dev/ttyUSB0 --id 0 --kt 0.01
python convert_current_to_torque.py --loop --interval 0.5 --kt 0.02
"""
import time
import argparse
import serial
import fashionstar_uart_sdk as uservo


def parse_args():
    p = argparse.ArgumentParser(description="Read servo current and convert to torque (Nm = Kt * A)")
    p.add_argument('--port', '-p', default='/dev/ttyUSB0', help='Serial port')
    p.add_argument('--baud', '-b', type=int, default=115200, help='Baudrate')
    p.add_argument('--id', '-i', type=int, default=0, help='Servo ID')
    p.add_argument('--kt', type=float, default=0.01, help='Torque constant Kt (Nm/A). Set according to motor datasheet')
    p.add_argument('--loop', action='store_true', help='Continuously read current and print torque')
    p.add_argument('--interval', type=float, default=0.5, help='Interval seconds when --loop is used')
    return p.parse_args()


def open_manager(port, baud):
    uart = serial.Serial(port=port, baudrate=baud, parity=serial.PARITY_NONE, stopbits=1, bytesize=8, timeout=0)
    return uservo.UartServoManager(uart)


def read_current(control, servo_id):
    """Return current in Amperes as float (same unit as SDK returns)."""
    return control.query_current(servo_id)


def main():
    args = parse_args()
    try:
        control = open_manager(args.port, args.baud)
    except Exception as e:
        print(f"Failed to open serial port {args.port}: {e}")
        return

    def print_once():
        try:
            current = read_current(control, args.id)
        except Exception as e:
            print(f"Failed to read current: {e}")
            return
        torque = current * args.kt
        print(f"Servo ID {args.id}: Current {current:.3f} A -> Torque {torque:.6f} Nm (Kt={args.kt})")

    if args.loop:
        try:
            while True:
                print_once()
                time.sleep(args.interval)
        except KeyboardInterrupt:
            print('\nStopped by user')
    else:
        print_once()


if __name__ == '__main__':
    main()
