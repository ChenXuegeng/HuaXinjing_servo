#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
实时重力补偿控制脚本 (只进行一次阻尼功率设置，持续监测角度和电流变化)

工作原理:
1. 舵机进入阻尼模式，读取实时角度和电流
2. 计算负载扭矩 = (实际电流 - 空载电流) × Kt
3. 根据负载扭矩，动态调整阻尼功率来抵消部分重力
4. 使舵机能被轻松推动，同时不会因重力剧烈下坠

使用示例:
rosrun fashionstar_servo_py gravity_compensation_monitor.py                          # 默认持续循环读取
rosrun fashionstar_servo_py gravity_compensation_monitor.py --once                   # 只读取一次
rosrun fashionstar_servo_py gravity_compensation_monitor.py --id 1 --interval 0.2 --kt 0.946  # 自定义参数持续循环
"""
import time
import argparse
import serial
import fashionstar_uart_sdk as uservo

# ==================== 硬件参数配置 ====================
SERVO_PORT_NAME = '/dev/ttyUSB0'  # USB 转 TTL 端口号
SERVO_BAUDRATE = 115200           # 舵机波特率
SERVO_ID = 1                      # 舵机 ID
DAMPING_POWER = 1000               # 阻尼模式功率(mW)
TORQUE_CONSTANT = 2.45 / 3.0      # 扭矩常数 Kt (Nm/A) - 25KG 系列官网参数估算
                                    # 根据管网该舵机图表精算 Kt 约等于 0.946，需测试哪个更准
IDLE_CURRENT = 0.00               # 空载电流 (A) - 舵机维持位置时的基础待机电流
READ_INTERVAL = 0.5               # 读取间隔(秒)
# ===================================================


def parse_args():
    """解析命令行参数"""
    parser = argparse.ArgumentParser(description='阻尼模式下读取角度/电流，并输出重力补偿扭矩估算值')
    parser.add_argument('--port', '-p', default=SERVO_PORT_NAME, help='串口端口 (默认: {})'.format(SERVO_PORT_NAME))
    parser.add_argument('--baud', '-b', type=int, default=SERVO_BAUDRATE, help='波特率 (默认: {})'.format(SERVO_BAUDRATE))
    parser.add_argument('--id', '-i', type=int, default=SERVO_ID, help='舵机 ID (默认: {})'.format(SERVO_ID))
    parser.add_argument('--damping-power', type=int, default=DAMPING_POWER, help='阻尼功率(mW) (默认: {})'.format(DAMPING_POWER))
    parser.add_argument('--kt', type=float, default=TORQUE_CONSTANT, help='扭矩常数 Kt (Nm/A) (默认: {:.3f})'.format(TORQUE_CONSTANT))
    parser.add_argument('--idle', type=float, default=IDLE_CURRENT, help='空载电流 (A) (默认: {:.3f})'.format(IDLE_CURRENT))
    parser.add_argument('--interval', type=float, default=READ_INTERVAL, help='读取间隔(秒) (默认: {})'.format(READ_INTERVAL))
    parser.add_argument('--once', action='store_true', help='只读取一次 (默认为持续循环模式)')
    return parser.parse_args()


def open_manager(port, baud):
    """打开串口并初始化舵机管理器"""
    uart = serial.Serial(
        port=port,
        baudrate=baud,
        parity=serial.PARITY_NONE,
        stopbits=1,
        bytesize=8,
        timeout=0,
    )
    return uservo.UartServoManager(uart)


def read_servo_angle(control, servo_id):
    """读取舵机角度 (单位: 度)"""
    return control.query_servo_angle(servo_id)


def read_servo_current(control, servo_id):
    """读取舵机电流 (单位: A)"""
    return control.query_current(servo_id)


def estimate_torque(current, idle_current, kt):
    """根据电流和扭矩常数估算扭矩 (单位: Nm)
    
    公式：扭矩 = (实际电流 - 空载电流) × Kt
    若结果 < 0 则归零（不输出负伤扭矩）
    """
    net_current = max(0, current - idle_current)
    return net_current * kt


def main():
    """主程序：进入阻尼模式，读取角度/电流，并输出重力补偿扭矩估算值"""
    args = parse_args()

    try:
        print('正在打开串口 {} ...'.format(args.port))
        control = open_manager(args.port, args.baud)
        print('串口打开成功！')
    except Exception as e:
        print('串口打开失败！请确认: 1.串口号是否正确 2.是否给了权限 (sudo chmod 777 /dev/ttyUSB0)')
        print('错误信息: {}'.format(e))
        return

    try:
        # 先切换到阻尼模式，方便外力推动和读取姿态变化
        control.set_damping(args.id, args.damping_power)
        print('已切换到阻尼模式: ID={}, power={}mW'.format(args.id, args.damping_power))
        # 等待一下让舵机进入阻尼模式并稳定
        time.sleep(0.5)
    except Exception as e:
        print('切换阻尼模式失败！请检查舵机ID、供电和通信。')
        print('错误信息: {}'.format(e))
        return

    def print_once():
        """读取一次角度和电流，并打印估算扭矩"""
        try:
            angle = read_servo_angle(control, args.id)
            current = read_servo_current(control, args.id)
        except Exception as e:
            print('读取失败！请检查: 1.舵机是否通电 2.通信线接对没 3.ID是否正确')
            print('错误信息: {}'.format(e))
            return
        
        # 检查返回值有效性
        if angle is None or current is None:
            print('读取到无效数据 (angle={}, current={})'.format(angle, current))
            return

        torque = estimate_torque(current, args.idle, args.kt)
        load_current = max(0, current - args.idle)
        print('舵机 [ID:{}] 角度: {:7.2f}° | 电流: {:6.3f}A | 负载电流: {:6.3f}A | 补偿扭矩(Kt={:.3f}): {:8.6f}Nm'.format(
            args.id, angle, current, load_current, args.kt, torque
        ))

    if not args.once:
        print('进入持续读取模式 (每 {:.1f} 秒读取一次，按 Ctrl+C 停止)...'.format(args.interval))
        try:
            while True:
                print_once()
                time.sleep(args.interval)
        except KeyboardInterrupt:
            print('\n已停止')
    else:
        print_once()


if __name__ == '__main__':
    main()
