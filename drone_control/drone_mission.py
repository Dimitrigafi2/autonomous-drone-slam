#!/usr/bin/env python3
"""
drone_mission.py
ROS2 + MAVROS control:
Takeoff -> Fly square -> Land (STABLE VERSION)
"""

import rclpy
from rclpy.node import Node
from geometry_msgs.msg import PoseStamped
from mavros_msgs.srv import CommandBool, SetMode, CommandTOL
import time


class DroneMission(Node):

    def __init__(self):
        super().__init__('drone_mission')

        # Publisher
        self.setpoint_pub = self.create_publisher(
            PoseStamped,
            '/mavros/setpoint_position/local',
            10
        )

        # Service clients
        self.mode_client    = self.create_client(SetMode,     '/mavros/set_mode')
        self.arm_client     = self.create_client(CommandBool, '/mavros/cmd/arming')
        self.takeoff_client = self.create_client(CommandTOL,  '/mavros/cmd/takeoff')
        self.land_client    = self.create_client(CommandTOL,  '/mavros/cmd/land')

        # Wait for services
        self.get_logger().info('Waiting for MAVROS services...')
        for client in [self.mode_client, self.arm_client,
                       self.takeoff_client, self.land_client]:
            client.wait_for_service()

        self.get_logger().info('All services ready.')

    # -------------------------
    # INITIAL SETPOINT STREAM
    # -------------------------
    def send_initial_setpoints(self):
        msg = PoseStamped()
        msg.header.frame_id = 'map'
        msg.pose.position.x = 0.0
        msg.pose.position.y = 0.0
        msg.pose.position.z = 0.0
        msg.pose.orientation.w = 1.0

        self.get_logger().info('Sending initial setpoints...')

        for _ in range(100):
            msg.header.stamp = self.get_clock().now().to_msg()
            self.setpoint_pub.publish(msg)
            time.sleep(0.1)  # 🔥 REDUCED to 10 Hz

    # -------------------------
    # MODE
    # -------------------------
    def set_mode(self, mode):
        req = SetMode.Request()
        req.custom_mode = mode
        self.mode_client.call_async(req)
        self.get_logger().info(f'Mode set to {mode}')

    # -------------------------
    # ARM
    # -------------------------
    def arm(self):
        req = CommandBool.Request()
        req.value = True
        self.arm_client.call_async(req)
        self.get_logger().info('Motors armed')

    # -------------------------
    # TAKEOFF
    # -------------------------
    def takeoff(self, altitude):
        req = CommandTOL.Request()
        req.altitude = float(altitude)
        self.takeoff_client.call_async(req)

        self.get_logger().info(f'Taking off to {altitude} m')
        time.sleep(8.0)

        #  NEW: stabilization delay after takeoff
        self.get_logger().info('Stabilizing after takeoff...')
        time.sleep(2.0)

    # -------------------------
    # MOVE FUNCTION
    # -------------------------
    def go_to(self, x, y, z, duration=5.0):
        msg = PoseStamped()
        msg.header.frame_id = 'map'
        msg.pose.position.x = float(x)
        msg.pose.position.y = float(y)
        msg.pose.position.z = float(z)
        msg.pose.orientation.w = 1.0

        self.get_logger().info(f'Flying to ({x}, {y}, {z})')

        start = time.time()
        while time.time() - start < duration:
            msg.header.stamp = self.get_clock().now().to_msg()
            self.setpoint_pub.publish(msg)
            time.sleep(0.1)  # 🔥 REDUCED to 10 Hz

    # -------------------------
    # LAND
    # -------------------------
    def land(self):
        #  NEW: stabilization before landing
        self.get_logger().info('Stabilizing before landing...')
        time.sleep(2.0)

        req = CommandTOL.Request()
        req.altitude = 0.0
        self.land_client.call_async(req)

        self.get_logger().info('Landing...')
        time.sleep(6.0)

    # -------------------------
    # MAIN MISSION
    # -------------------------
    def run_mission(self):
        self.get_logger().info('=== MISSION START ===')

        # REQUIRED: send setpoints BEFORE GUIDED
        self.send_initial_setpoints()

        # Set mode
        self.set_mode('GUIDED')
        time.sleep(2.0)

        # Arm
        self.arm()
        time.sleep(2.0)

        # Takeoff
        self.takeoff(5.0)

        # Square trajectory
        self.get_logger().info('Flying square pattern...')
        self.go_to(5.0, 0.0, 5.0)
        self.go_to(5.0, 5.0, 5.0)
        self.go_to(0.0, 5.0, 5.0)
        self.go_to(0.0, 0.0, 5.0)

        # Land
        self.land()

        self.get_logger().info('=== MISSION COMPLETE ===')


# -------------------------
# MAIN
# -------------------------
def main():
    rclpy.init()
    node = DroneMission()
    node.run_mission()
    rclpy.shutdown()


if __name__ == '__main__':
    main()