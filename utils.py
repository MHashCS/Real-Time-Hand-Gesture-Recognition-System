import math
import numpy as np

class KalmanFilter:
    """
    A Kalman Filter implementation for smoothing mouse movements.
    It helps to reduce jitter from the hand tracking by predicting the next position
    based on previous velocity.
    """
    def __init__(self, process_noise=0.005, measurement_noise=0.1):
        # State vector [x, y, dx, dy]
        # x, y: Current position
        # dx, dy: Velocity (change in position)
        self.state = np.zeros(4, dtype=np.float32)
        
        # State covariance matrix (uncertainty in the state)
        self.P = np.eye(4, dtype=np.float32)
        
        # State transition matrix (assuming constant velocity model)
        # New Position = Old Position + Velocity
        # x_new = x + dx
        # y_new = y + dy
        self.F = np.array([[1, 0, 1, 0],
                           [0, 1, 0, 1],
                           [0, 0, 1, 0],
                           [0, 0, 0, 1]], dtype=np.float32)
        
        # Measurement matrix (we only measure x and y directly from the camera)
        self.H = np.array([[1, 0, 0, 0],
                           [0, 1, 0, 0]], dtype=np.float32)
        
        # Process noise covariance (how much we trust our model)
        self.Q = np.eye(4, dtype=np.float32) * process_noise
        
        # Measurement noise covariance (how much noise is in the camera input)
        self.R = np.eye(2, dtype=np.float32) * measurement_noise

    def predict(self):
        """Predict the next state based on the previous state and velocity."""
        # Predict state
        self.state = np.dot(self.F, self.state)
        # Predict covariance
        self.P = np.dot(np.dot(self.F, self.P), self.F.T) + self.Q
        return self.state[0], self.state[1]

    def update(self, mx, my):
        """
        Update the filter with a new measurement (mx, my) from the camera.
        Returns the smoothed (x, y) coordinates.
        """
        # Measurement vector
        z = np.array([mx, my], dtype=np.float32)
        
        # Innovation (difference between measurement and prediction)
        y = z - np.dot(self.H, self.state)
        
        # Innovation covariance
        S = np.dot(np.dot(self.H, self.P), self.H.T) + self.R
        
        # Kalman gain (decides how much to trust the measurement vs prediction)
        K = np.dot(np.dot(self.P, self.H.T), np.linalg.inv(S))
        
        # Update state with the new measurement
        self.state = self.state + np.dot(K, y)
        
        # Update covariance
        self.P = self.P - np.dot(np.dot(K, self.H), self.P)
        
        return self.state[0], self.state[1]

class GeometryUtils:
    """Helper functions for geometric calculations."""
    
    @staticmethod
    def calculate_distance(p1, p2):
        """Calculates the Euclidean distance between two points (x, y)."""
        return math.hypot(p2[0] - p1[0], p2[1] - p1[1])

    @staticmethod
    def calculate_angle(p1, p2):
        """
        Calculates the angle in degrees between two points relative to the horizontal axis.
        Useful for detecting rotation gestures.
        """
        dx = p2[0] - p1[0]
        dy = p2[1] - p1[1]
        return math.degrees(math.atan2(dy, dx))
