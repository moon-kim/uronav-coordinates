#!/usr/bin/env python3
"""
Coordinate Processor Class for UroNav Needle Position Data.
Handles coordinate filtering, analysis, and export functionality.
"""

import json
import pandas as pd
import numpy as np
from pathlib import Path
from typing import List, Dict, Any, Tuple, Optional
from datetime import datetime


class CoordinateProcessor:
    """Process and analyze needle position coordinates."""
    
    def __init__(self, coordinates: Optional[List[List[float]]] = None):
        """
        Initialize the coordinate processor.
        
        Args:
            coordinates: List of [x, y, z] coordinate triplets
        """
        self.raw_coordinates = coordinates or []
        self.filtered_coordinates = []
        self.formatted_coordinates = []
        self.statistics = {}
        
    def load_coordinates(self, coordinates: List[List[float]]) -> None:
        """Load raw coordinates into the processor."""
        self.raw_coordinates = coordinates
        
    def filter_coordinates(self, threshold: float = 0.1, 
                          coordinate_range: Optional[Dict[str, Tuple[float, float]]] = None) -> List[List[float]]:
        """
        Filter coordinates based on threshold and optional range constraints.
        
        Args:
            threshold: Minimum absolute value for any coordinate component
            coordinate_range: Optional dict with 'x', 'y', 'z' keys containing (min, max) tuples
            
        Returns:
            List of filtered coordinates
        """
        if not self.raw_coordinates:
            return []
        
        filtered = []
        
        for coord in self.raw_coordinates:
            # Validate coordinate - check for NaN, Inf, or invalid values
            if len(coord) != 3:
                continue
            
            x, y, z = coord
            if not all(np.isfinite([x, y, z])):
                continue
            
            # Check if coordinates are within reasonable medical range (±20000 mm = ±20 m)
            # This is more appropriate for prostate biopsy procedures
            if any(abs(val) > 20000 for val in coord):
                continue
            
            # Check threshold - at least one component should be above threshold
            if not any(abs(val) > threshold for val in coord):
                continue
            
            # Check coordinate ranges if specified
            if coordinate_range:
                valid = True
                
                if 'x' in coordinate_range:
                    x_min, x_max = coordinate_range['x']
                    if not (x_min <= x <= x_max):
                        valid = False
                
                if 'y' in coordinate_range:
                    y_min, y_max = coordinate_range['y']
                    if not (y_min <= y <= y_max):
                        valid = False
                
                if 'z' in coordinate_range:
                    z_min, z_max = coordinate_range['z']
                    if not (z_min <= z <= z_max):
                        valid = False
                
                if not valid:
                    continue
            
            filtered.append(coord)
        
        self.filtered_coordinates = filtered
        return filtered
    
    def format_coordinates(self, precision: int = 3) -> List[Dict[str, Any]]:
        """
        Format coordinates into structured dictionary format.
        
        Args:
            precision: Number of decimal places for rounding
            
        Returns:
            List of formatted coordinate dictionaries
        """
        if not self.filtered_coordinates:
            self.filter_coordinates()  # Apply default filtering if not done
        
        formatted = []
        for i, coord in enumerate(self.filtered_coordinates):
            formatted_coord = {
                'point_index': i + 1,
                'x_mm': round(coord[0], precision),
                'y_mm': round(coord[1], precision),
                'z_mm': round(coord[2], precision)
            }
            formatted.append(formatted_coord)
        
        self.formatted_coordinates = formatted
        return formatted
    
    def calculate_statistics(self) -> Dict[str, Any]:
        """Calculate comprehensive statistics for the coordinates."""
        if not self.filtered_coordinates:
            return {}
        
        coords_array = np.array(self.filtered_coordinates)
        
        # Basic statistics
        stats = {
            'total_raw_coordinates': len(self.raw_coordinates),
            'meaningful_coordinates': len(self.filtered_coordinates),
            'coordinate_ranges': {
                'x_min': float(coords_array[:, 0].min()),
                'x_max': float(coords_array[:, 0].max()),
                'x_range': float(coords_array[:, 0].max() - coords_array[:, 0].min()),
                'y_min': float(coords_array[:, 1].min()),
                'y_max': float(coords_array[:, 1].max()),
                'y_range': float(coords_array[:, 1].max() - coords_array[:, 1].min()),
                'z_min': float(coords_array[:, 2].min()),
                'z_max': float(coords_array[:, 2].max()),
                'z_range': float(coords_array[:, 2].max() - coords_array[:, 2].min())
            },
            'coordinate_means': {
                'x_mean': float(coords_array[:, 0].mean()),
                'y_mean': float(coords_array[:, 1].mean()),
                'z_mean': float(coords_array[:, 2].mean())
            },
            'coordinate_std': {
                'x_std': float(coords_array[:, 0].std()),
                'y_std': float(coords_array[:, 1].std()),
                'z_std': float(coords_array[:, 2].std())
            }
        }
        
        # Distance analysis
        if len(coords_array) > 1:
            distances = []
            for i in range(len(coords_array) - 1):
                dist = np.sqrt(np.sum((coords_array[i+1] - coords_array[i])**2))
                distances.append(dist)
            
            stats['distance_analysis'] = {
                'total_path_length_mm': float(sum(distances)),
                'average_step_size_mm': float(np.mean(distances)),
                'max_step_size_mm': float(max(distances)),
                'min_step_size_mm': float(min(distances)),
                'step_size_std_mm': float(np.std(distances))
            }
        
        # Spatial analysis
        stats['spatial_analysis'] = {
            'bounding_box_volume_mm3': float(
                stats['coordinate_ranges']['x_range'] * 
                stats['coordinate_ranges']['y_range'] * 
                stats['coordinate_ranges']['z_range']
            ),
            'centroid': {
                'x_mm': stats['coordinate_means']['x_mean'],
                'y_mm': stats['coordinate_means']['y_mean'],
                'z_mm': stats['coordinate_means']['z_mean']
            }
        }
        
        # Pattern analysis
        stats['pattern_analysis'] = self._analyze_patterns(coords_array)
        
        self.statistics = stats
        return stats
    
    def _analyze_patterns(self, coords_array: np.ndarray) -> Dict[str, Any]:
        """Analyze movement patterns in the coordinates."""
        patterns = {}
        
        if len(coords_array) < 2:
            return patterns
        
        # Analyze dominant movement directions
        movements = coords_array[1:] - coords_array[:-1]
        
        # Count movements primarily in each axis
        x_dominant = np.sum(np.abs(movements[:, 0]) > np.abs(movements[:, 1]) + np.abs(movements[:, 2]))
        y_dominant = np.sum(np.abs(movements[:, 1]) > np.abs(movements[:, 0]) + np.abs(movements[:, 2]))
        z_dominant = np.sum(np.abs(movements[:, 2]) > np.abs(movements[:, 0]) + np.abs(movements[:, 1]))
        
        patterns['movement_analysis'] = {
            'x_dominant_movements': int(x_dominant),
            'y_dominant_movements': int(y_dominant),
            'z_dominant_movements': int(z_dominant),
            'total_movements': len(movements)
        }
        
        # Analyze coordinate clustering
        patterns['clustering'] = self._analyze_clustering(coords_array)
        
        return patterns
    
    def _analyze_clustering(self, coords_array: np.ndarray) -> Dict[str, Any]:
        """Analyze coordinate clustering patterns."""
        clustering = {}
        
        # Simple clustering analysis based on coordinate densities
        for axis_idx, axis_name in enumerate(['x', 'y', 'z']):
            axis_coords = coords_array[:, axis_idx]
            
            # Find coordinates near zero (within 10% of range)
            coord_range = axis_coords.max() - axis_coords.min()
            near_zero = np.sum(np.abs(axis_coords) < coord_range * 0.1)
            
            clustering[f'{axis_name}_near_zero_count'] = int(near_zero)
            clustering[f'{axis_name}_near_zero_percentage'] = float(near_zero / len(axis_coords) * 100)
        
        return clustering
    
    def export_to_csv(self, filename: str = "needle_coordinates.csv") -> str:
        """
        Export coordinates to CSV format.
        
        Args:
            filename: Output CSV filename
            
        Returns:
            Path to created CSV file
        """
        if not self.formatted_coordinates:
            self.format_coordinates()
        
        df = pd.DataFrame(self.formatted_coordinates)
        df.to_csv(filename, index=False)
        
        return filename
    
    def export_to_json(self, filename: str = "needle_coordinates.json", 
                      include_metadata: bool = True) -> str:
        """
        Export coordinates to JSON format.
        
        Args:
            filename: Output JSON filename
            include_metadata: Whether to include statistics and metadata
            
        Returns:
            Path to created JSON file
        """
        if not self.formatted_coordinates:
            self.format_coordinates()
        
        if not self.statistics:
            self.calculate_statistics()
        
        data = {
            'coordinates': self.formatted_coordinates
        }
        
        if include_metadata:
            data['metadata'] = {
                'total_points': len(self.formatted_coordinates),
                'coordinate_system': 'DICOM Patient Coordinates (mm)',
                'axes_description': {
                    'x': 'Left/Right (negative=left, positive=right)',
                    'y': 'Anterior/Posterior (negative=anterior, positive=posterior)',
                    'z': 'Superior/Inferior (negative=superior, positive=inferior)'
                },
                'processing_timestamp': datetime.now().isoformat(),
                'statistics': self.statistics
            }
        
        with open(filename, 'w') as f:
            json.dump(data, f, indent=2)
        
        return filename
    
    def export_summary_report(self, filename: str = "coordinate_analysis_report.txt") -> str:
        """
        Export a human-readable summary report.
        
        Args:
            filename: Output text filename
            
        Returns:
            Path to created report file
        """
        if not self.statistics:
            self.calculate_statistics()
        
        report_lines = [
            "UroNav Needle Position Coordinate Analysis Report",
            "=" * 50,
            f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}",
            "",
            "COORDINATE SUMMARY",
            "-" * 20,
            f"Total raw coordinates: {self.statistics['total_raw_coordinates']}",
            f"Meaningful coordinates: {self.statistics['meaningful_coordinates']}",
            f"Filtering efficiency: {self.statistics['meaningful_coordinates']/self.statistics['total_raw_coordinates']*100:.1f}%",
            "",
            "COORDINATE RANGES",
            "-" * 18,
            f"X-axis: {self.statistics['coordinate_ranges']['x_min']:.3f} to {self.statistics['coordinate_ranges']['x_max']:.3f} mm (range: {self.statistics['coordinate_ranges']['x_range']:.3f} mm)",
            f"Y-axis: {self.statistics['coordinate_ranges']['y_min']:.3f} to {self.statistics['coordinate_ranges']['y_max']:.3f} mm (range: {self.statistics['coordinate_ranges']['y_range']:.3f} mm)",
            f"Z-axis: {self.statistics['coordinate_ranges']['z_min']:.3f} to {self.statistics['coordinate_ranges']['z_max']:.3f} mm (range: {self.statistics['coordinate_ranges']['z_range']:.3f} mm)",
            "",
            "SPATIAL ANALYSIS",
            "-" * 16,
            f"Bounding box volume: {self.statistics['spatial_analysis']['bounding_box_volume_mm3']:.3f} mm³",
            f"Centroid: ({self.statistics['spatial_analysis']['centroid']['x_mm']:.3f}, {self.statistics['spatial_analysis']['centroid']['y_mm']:.3f}, {self.statistics['spatial_analysis']['centroid']['z_mm']:.3f}) mm",
            ""
        ]
        
        # Add distance analysis if available
        if 'distance_analysis' in self.statistics:
            report_lines.extend([
                "TRAJECTORY ANALYSIS",
                "-" * 19,
                f"Total path length: {self.statistics['distance_analysis']['total_path_length_mm']:.3f} mm",
                f"Average step size: {self.statistics['distance_analysis']['average_step_size_mm']:.3f} mm",
                f"Maximum step size: {self.statistics['distance_analysis']['max_step_size_mm']:.3f} mm",
                f"Minimum step size: {self.statistics['distance_analysis']['min_step_size_mm']:.3f} mm",
                ""
            ])
        
        # Add pattern analysis if available
        if 'pattern_analysis' in self.statistics:
            movement = self.statistics['pattern_analysis']['movement_analysis']
            report_lines.extend([
                "MOVEMENT PATTERNS",
                "-" * 17,
                f"X-dominant movements: {movement['x_dominant_movements']} ({movement['x_dominant_movements']/movement['total_movements']*100:.1f}%)",
                f"Y-dominant movements: {movement['y_dominant_movements']} ({movement['y_dominant_movements']/movement['total_movements']*100:.1f}%)",
                f"Z-dominant movements: {movement['z_dominant_movements']} ({movement['z_dominant_movements']/movement['total_movements']*100:.1f}%)",
                ""
            ])
        
        # Write report to file
        with open(filename, 'w') as f:
            f.write('\n'.join(report_lines))
        
        return filename
    
    def export_all_formats(self, output_dir: str = ".", prefix: str = "needle") -> Dict[str, str]:
        """
        Export coordinates in all available formats.
        
        Args:
            output_dir: Output directory path
            prefix: Filename prefix
            
        Returns:
            Dictionary of format names to file paths
        """
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        files_created = {}
        
        # Export CSV
        csv_file = output_path / f"{prefix}_coordinates.csv"
        files_created['csv'] = self.export_to_csv(str(csv_file))
        
        # Export JSON
        json_file = output_path / f"{prefix}_coordinates.json"
        files_created['json'] = self.export_to_json(str(json_file))
        
        # Export summary report
        report_file = output_path / f"{prefix}_analysis_report.txt"
        files_created['report'] = self.export_summary_report(str(report_file))
        
        return files_created
    
    def get_notable_points(self, n_points: int = 10) -> List[Dict[str, Any]]:
        """
        Get notable points from the coordinate set (extremes, outliers, etc.).
        
        Args:
            n_points: Maximum number of points to return
            
        Returns:
            List of notable point descriptions
        """
        if not self.filtered_coordinates:
            return []
        
        coords_array = np.array(self.filtered_coordinates)
        notable_points = []
        
        # Add extreme points for each axis
        for axis_idx, axis_name in enumerate(['X', 'Y', 'Z']):
            axis_coords = coords_array[:, axis_idx]
            
            # Minimum point
            min_idx = np.argmin(axis_coords)
            notable_points.append({
                'type': f'{axis_name} Minimum',
                'point_index': int(min_idx + 1),
                'coordinates': [float(x) for x in coords_array[min_idx]],
                'value': float(axis_coords[min_idx]),
                'description': f'Point with minimum {axis_name}-coordinate'
            })
            
            # Maximum point
            max_idx = np.argmax(axis_coords)
            notable_points.append({
                'type': f'{axis_name} Maximum',
                'point_index': int(max_idx + 1),
                'coordinates': [float(x) for x in coords_array[max_idx]],
                'value': float(axis_coords[max_idx]),
                'description': f'Point with maximum {axis_name}-coordinate'
            })
        
        # Add start and end points
        notable_points.extend([
            {
                'type': 'Start Point',
                'point_index': 1,
                'coordinates': [float(x) for x in coords_array[0]],
                'value': None,
                'description': 'First point in the trajectory'
            },
            {
                'type': 'End Point',
                'point_index': len(coords_array),
                'coordinates': [float(x) for x in coords_array[-1]],
                'value': None,
                'description': 'Last point in the trajectory'
            }
        ])
        
        # Remove duplicates and limit to n_points
        seen_indices = set()
        unique_points = []
        for point in notable_points:
            if point['point_index'] not in seen_indices:
                unique_points.append(point)
                seen_indices.add(point['point_index'])
        
        return unique_points[:n_points] 