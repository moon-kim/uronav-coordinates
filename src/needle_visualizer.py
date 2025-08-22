#!/usr/bin/env python3
"""
Needle Visualizer Class for 3D Visualization of UroNav Needle Paths.
Handles creating 3D plots, 2D projections, and trajectory analysis.
"""

import json
import numpy as np
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d import Axes3D
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional
import pandas as pd


class NeedleVisualizer:
    """Create visualizations of needle paths from coordinate data."""
    
    def __init__(self, coordinates_file: Optional[str] = None, coordinates: Optional[List[Dict[str, float]]] = None):
        """
        Initialize the needle visualizer.
        
        Args:
            coordinates_file: Path to JSON file with coordinates
            coordinates: Direct coordinate data
        """
        self.coordinates = []
        self.coordinate_arrays = None
        
        if coordinates_file:
            self.load_coordinates_from_file(coordinates_file)
        elif coordinates:
            self.coordinates = coordinates
            self._prepare_coordinate_arrays()
    
    def load_coordinates_from_file(self, file_path: str) -> None:
        """Load coordinates from a JSON file."""
        file_path = Path(file_path)
        if not file_path.exists():
            raise FileNotFoundError(f"Coordinates file not found: {file_path}")
        
        with open(file_path, 'r') as f:
            data = json.load(f)
        
        # Handle different JSON formats
        if 'coordinates' in data:
            self.coordinates = data['coordinates']
        elif isinstance(data, list):
            self.coordinates = data
        else:
            raise ValueError("Invalid coordinate file format")
        
        self._prepare_coordinate_arrays()
    
    def _prepare_coordinate_arrays(self) -> None:
        """Prepare coordinate arrays for plotting."""
        if not self.coordinates:
            raise ValueError("No coordinates loaded")
        
        # Extract coordinate arrays
        x_coords = [coord['x_mm'] for coord in self.coordinates]
        y_coords = [coord['y_mm'] for coord in self.coordinates]
        z_coords = [coord['z_mm'] for coord in self.coordinates]
        
        # Convert to numpy arrays
        self.coordinate_arrays = {
            'x': np.array(x_coords),
            'y': np.array(y_coords),
            'z': np.array(z_coords)
        }
    
    def create_3d_visualization(self, output_file: str = 'needle_path_3d.png', 
                              show_arrows: bool = True, arrow_threshold: float = 100.0) -> plt.Figure:
        """Create a 3D visualization of the needle path."""
        if not self.coordinate_arrays:
            raise ValueError("No coordinates available for visualization")
        
        x = self.coordinate_arrays['x']
        y = self.coordinate_arrays['y']
        z = self.coordinate_arrays['z']
        
        # Create figure and 3D axes
        fig = plt.figure(figsize=(14, 10))
        ax = fig.add_subplot(111, projection='3d')
        
        # Plot the needle path as a line
        ax.plot(x, y, z, 'b-', linewidth=2, alpha=0.7, label='Needle Path')
        
        # Plot individual coordinate points
        ax.scatter(x, y, z, c='red', s=50, alpha=0.8, label='Needle Positions')
        
        # Highlight start and end points
        ax.scatter(x[0], y[0], z[0], c='green', s=100, alpha=1.0, label='Start Point')
        ax.scatter(x[-1], y[-1], z[-1], c='orange', s=100, alpha=1.0, label='End Point')
        
        # Add trajectory arrows to show direction
        if show_arrows:
            for i in range(len(x)-1):
                dx = x[i+1] - x[i]
                dy = y[i+1] - y[i]
                dz = z[i+1] - z[i]
                # Only show arrows for significant movements
                if abs(dx) > arrow_threshold or abs(dy) > arrow_threshold or abs(dz) > arrow_threshold:
                    ax.quiver(x[i], y[i], z[i], dx, dy, dz, 
                             length=200, color='blue', alpha=0.6, arrow_length_ratio=0.3)
        
        # Set labels and title
        ax.set_xlabel('X (mm) - Left/Right', fontsize=12)
        ax.set_ylabel('Y (mm) - Anterior/Posterior', fontsize=12)
        ax.set_zlabel('Z (mm) - Superior/Inferior', fontsize=12)
        ax.set_title('3D Needle Path Visualization - UroNav Prostate Biopsy', fontsize=16, fontweight='bold')
        
        # Add legend
        ax.legend(fontsize=10)
        
        # Set equal aspect ratio for better visualization
        self._set_equal_aspect_3d(ax, x, y, z)
        
        # Add grid
        ax.grid(True, alpha=0.3)
        
        # Rotate view for better perspective
        ax.view_init(elev=20, azim=45)
        
        # Save the plot
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"3D visualization saved as: {output_file}")
        
        return fig
    
    def create_2d_projections(self, output_file: str = 'needle_path_2d.png') -> plt.Figure:
        """Create 2D projections of the needle path."""
        if not self.coordinate_arrays:
            raise ValueError("No coordinates available for visualization")
        
        x = self.coordinate_arrays['x']
        y = self.coordinate_arrays['y']
        z = self.coordinate_arrays['z']
        
        # Create figure with 3 subplots (XY, XZ, YZ projections)
        fig, (ax1, ax2, ax3) = plt.subplots(1, 3, figsize=(18, 6))
        
        # XY projection (Top view - looking down from above)
        self._create_2d_projection(ax1, x, y, 'X (mm) - Left/Right', 'Y (mm) - Anterior/Posterior', 'XY Projection (Top View)')
        
        # XZ projection (Front view - looking from front)
        self._create_2d_projection(ax2, x, z, 'X (mm) - Left/Right', 'Z (mm) - Superior/Inferior', 'XZ Projection (Front View)')
        
        # YZ projection (Side view - looking from side)
        self._create_2d_projection(ax3, y, z, 'Y (mm) - Anterior/Posterior', 'Z (mm) - Superior/Inferior', 'YZ Projection (Side View)')
        
        # Add main title
        fig.suptitle('2D Needle Path Projections - UroNav Prostate Biopsy', fontsize=16, fontweight='bold')
        
        # Save the plot
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"2D projections saved as: {output_file}")
        
        return fig
    
    def _create_2d_projection(self, ax, coord1, coord2, xlabel, ylabel, title):
        """Helper method to create a single 2D projection."""
        ax.plot(coord1, coord2, 'b-', linewidth=2, alpha=0.7)
        ax.scatter(coord1, coord2, c='red', s=30, alpha=0.8)
        ax.scatter(coord1[0], coord2[0], c='green', s=80, alpha=1.0, label='Start')
        ax.scatter(coord1[-1], coord2[-1], c='orange', s=80, alpha=1.0, label='End')
        ax.set_xlabel(xlabel)
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        ax.grid(True, alpha=0.3)
        ax.legend()
        ax.set_aspect('equal')
    
    def create_trajectory_analysis(self, output_file: str = 'needle_trajectory_analysis.png') -> plt.Figure:
        """Create trajectory analysis plots."""
        if not self.coordinate_arrays:
            raise ValueError("No coordinates available for visualization")
        
        x = self.coordinate_arrays['x']
        y = self.coordinate_arrays['y']
        z = self.coordinate_arrays['z']
        
        # Calculate distances between consecutive points
        distances = []
        cumulative_distance = [0]
        for i in range(len(x)-1):
            dist = np.sqrt((x[i+1]-x[i])**2 + (y[i+1]-y[i])**2 + (z[i+1]-z[i])**2)
            distances.append(dist)
            cumulative_distance.append(cumulative_distance[-1] + dist)
        
        # Create figure with subplots (3 2D plots + 1 3D plot)
        fig = plt.figure(figsize=(16, 12))
        ax1 = fig.add_subplot(2, 2, 1)
        ax2 = fig.add_subplot(2, 2, 2)
        ax3 = fig.add_subplot(2, 2, 3)
        ax4 = fig.add_subplot(2, 2, 4, projection='3d')
        
        # Plot 1: Distance between consecutive points
        ax1.plot(range(1, len(distances)+1), distances, 'bo-', linewidth=2, markersize=6)
        ax1.set_xlabel('Point Index')
        ax1.set_ylabel('Distance (mm)')
        ax1.set_title('Distance Between Consecutive Points')
        ax1.grid(True, alpha=0.3)
        
        # Plot 2: Cumulative distance
        ax2.plot(range(len(cumulative_distance)), cumulative_distance, 'ro-', linewidth=2, markersize=6)
        ax2.set_xlabel('Point Index')
        ax2.set_ylabel('Cumulative Distance (mm)')
        ax2.set_title('Cumulative Distance Traveled')
        ax2.grid(True, alpha=0.3)
        
        # Plot 3: Coordinate components over time
        point_indices = range(len(x))
        ax3.plot(point_indices, x, 'r-', linewidth=2, label='X (Left/Right)', alpha=0.8)
        ax3.plot(point_indices, y, 'g-', linewidth=2, label='Y (Anterior/Posterior)', alpha=0.8)
        ax3.plot(point_indices, z, 'b-', linewidth=2, label='Z (Superior/Inferior)', alpha=0.8)
        ax3.set_xlabel('Point Index')
        ax3.set_ylabel('Coordinate (mm)')
        ax3.set_title('Coordinate Components Over Trajectory')
        ax3.legend()
        ax3.grid(True, alpha=0.3)
        
        # Plot 4: 3D trajectory with color-coded progression
        scatter = ax4.scatter(x, y, z, c=range(len(x)), cmap='viridis', alpha=0.8)
        ax4.plot(x, y, z, 'k-', linewidth=1, alpha=0.5)
        ax4.set_xlabel('X (mm)')
        ax4.set_ylabel('Y (mm)')
        ax4.set_zlabel('Z (mm)')
        ax4.set_title('3D Trajectory (Color = Progression)')
        cbar = plt.colorbar(scatter, ax=ax4, shrink=0.8)
        cbar.set_label('Point Index')
        
        # Add main title
        fig.suptitle('Needle Trajectory Analysis - UroNav Prostate Biopsy', fontsize=16, fontweight='bold')
        
        # Save the plot
        plt.tight_layout()
        plt.savefig(output_file, dpi=300, bbox_inches='tight')
        print(f"Trajectory analysis saved as: {output_file}")
        
        return fig
    
    def _set_equal_aspect_3d(self, ax, x, y, z):
        """Set equal aspect ratio for 3D plot."""
        max_range = np.array([x.max()-x.min(), y.max()-y.min(), z.max()-z.min()]).max() / 2.0
        mid_x = (x.max()+x.min()) * 0.5
        mid_y = (y.max()+y.min()) * 0.5
        mid_z = (z.max()+z.min()) * 0.5
        ax.set_xlim(mid_x - max_range, mid_x + max_range)
        ax.set_ylim(mid_y - max_range, mid_y + max_range)
        ax.set_zlim(mid_z - max_range, mid_z + max_range)
    
    def create_all_visualizations(self, output_dir: str = ".", prefix: str = "needle") -> Dict[str, str]:
        """Create all visualization types and save to files."""
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        files_created = {}
        
        try:
            # Create 3D visualization
            fig1 = self.create_3d_visualization(
                output_file=output_path / f"{prefix}_path_3d.png"
            )
            files_created['3d_visualization'] = str(output_path / f"{prefix}_path_3d.png")
            plt.close(fig1)
            
            # Create 2D projections
            fig2 = self.create_2d_projections(
                output_file=output_path / f"{prefix}_path_2d.png"
            )
            files_created['2d_projections'] = str(output_path / f"{prefix}_path_2d.png")
            plt.close(fig2)
            
            # Create trajectory analysis
            fig3 = self.create_trajectory_analysis(
                output_file=output_path / f"{prefix}_trajectory_analysis.png"
            )
            files_created['trajectory_analysis'] = str(output_path / f"{prefix}_trajectory_analysis.png")
            plt.close(fig3)
            
            print(f"\nAll visualizations created successfully in {output_path}!")
            
        except Exception as e:
            print(f"Error creating visualizations: {e}")
            raise
        
        return files_created
    
    def get_trajectory_statistics(self) -> Dict[str, Any]:
        """Calculate trajectory-specific statistics."""
        if not self.coordinate_arrays:
            raise ValueError("No coordinates available for analysis")
        
        x = self.coordinate_arrays['x']
        y = self.coordinate_arrays['y']
        z = self.coordinate_arrays['z']
        
        # Calculate distances between consecutive points
        distances = []
        for i in range(len(x)-1):
            dist = np.sqrt((x[i+1]-x[i])**2 + (y[i+1]-y[i])**2 + (z[i+1]-z[i])**2)
            distances.append(dist)
        
        total_distance = sum(distances)
        
        stats = {
            'total_points': len(x),
            'total_path_length_mm': round(total_distance, 3),
            'average_step_size_mm': round(np.mean(distances), 3),
            'max_step_size_mm': round(max(distances), 3),
            'min_step_size_mm': round(min(distances), 3),
            'coordinate_ranges': {
                'x_range_mm': round(x.max() - x.min(), 3),
                'y_range_mm': round(y.max() - y.min(), 3),
                'z_range_mm': round(z.max() - z.min(), 3)
            },
            'bounding_box_volume_mm3': round(
                (x.max() - x.min()) * (y.max() - y.min()) * (z.max() - z.min()), 3
            )
        }
        
        return stats 