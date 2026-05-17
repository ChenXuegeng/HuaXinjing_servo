# fashionstar_servo_py — 环境与使用说明

本文档包含在 Ubuntu + ROS Noetic 环境下，运行 `fashionstar_servo_py` 系列脚本所需的详细配置与排查步骤。

## 1. 系统与 ROS 版本

- 推荐操作系统：Ubuntu 20.04 LTS
- 推荐 ROS 发行版：ROS Noetic

安装 ROS Noetic（官方简要流程，详见 ROS 官方文档）：

```bash
此处略
```

添加 ROS 环境变量到 shell：

```bash
echo "source /opt/ros/noetic/setup.bash" >> ~/.bashrc
source ~/.bashrc
```

安装依赖构建工具：

```bash
sudo apt install -y python3-rosdep python3-rosinstall python3-rosinstall-generator python3-wstool build-essential
sudo rosdep init || true
rosdep update
```

## 2. Python 环境（建议使用 Conda 或 virtualenv）

- 建议创建隔离环境（示例使用 conda）：

```bash
conda create -n lerobot python=3.10 -y
conda activate lerobot
```

或使用 `virtualenv` / `venv`：

```bash
python3 -m venv .venv
source .venv/bin/activate
```

安装 Python 包（在虚拟环境中执行）：

```bash
pip install pyserial
# 如果有 pip 包发布：
pip install fashionstar_uart_sdk || true
```

注：`fashionstar_uart_sdk` 若为本地库或私有包，请按照其 README 安装（例如通过 `pip install .` 在源码目录安装，或将库路径加入 `PYTHONPATH`）。

## 3. 系统设备与权限（串口）

- 常见串口设备：`/dev/ttyUSB0`, `/dev/ttyACM0` 等。
- 查看设备：

```bash
ls -l /dev/ttyUSB* /dev/ttyACM* || true
```

- 临时授权（测试用）：

```bash
sudo chmod 666 /dev/ttyUSB0
```

## 4. Catkin 工作空间（工程构建）

假设工作区位于 `~/Code/HXJ_servo_0/servo_ws`：

```bash
cd ~/Code/HXJ_servo_0/servo_ws
catkin_make
source devel/setup.bash
```

如改动 `package.xml` 或 `CMakeLists.txt`，重新 `catkin_make` 并 `source`。

## 5. 运行脚本（rosrun / 直接 python）

推荐使用 `rosrun` 启动（方便与 ROS 集成））：

```bash
# 启动 ROS Master（若尚未启动）
roscore &

# 在新终端运行发布者节点（读取舵机并发布角度）
rosrun fashionstar_servo_py servo_angle_reader.py

# 另一个终端运行订阅者节点（接收并打印角度）
rosrun fashionstar_servo_py servo_angle_subscriber.py
```

也可以直接用 `python3` 运行脚本（适合调试）：

```bash
python3 src/fashionstar_servo_py/scripts/servo_angle_reader.py
```

## 6. 常用调试命令

- 查看活跃话题： `rostopic list`
- 查看话题类型： `rostopic type /servo_angles`
- 打印话题消息： `rostopic echo /servo_angles`
- 查看节点： `rosnode list`
- 查看节点详细信息： `rosnode info /node_name`

检查串口是否可用：

```bash
python3 -c "import serial; print(serial.tools.list_ports.comports())"
```

## 7. 依赖与打包说明

- ROS 包需要在 `package.xml` 中声明依赖（例如 `rospy`、`std_msgs`）。
- 如果你的脚本依赖 `fashionstar_uart_sdk`，确保该库对当前 Python 环境可见（通过 `pip install`、`PYTHONPATH` 或 site-packages 安装）。

## 8. 常见问题与解决

- `rosrun` 找不到脚本：
  - 确保脚本位于包的 `scripts/` 目录并且有可执行权限：

```bash
chmod +x src/fashionstar_servo_py/scripts/*.py
```

  - 重新 `catkin_make` 并 `source devel/setup.bash`。

- `rosnode list` 只有 `/rosout`：说明节点没有成功运行或已退出，检查运行时终端输出。
- 串口读取失败：检查设备权限、物理接线、电源是否接通，使用 `ls -l /dev/ttyUSB*` 与 `dmesg` 查看设备信息。
