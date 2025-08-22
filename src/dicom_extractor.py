#!/usr/bin/env python3
"""
DICOM Extractor Class for UroNav Needle Position Extraction.
Handles parsing DICOM files and extracting needle position coordinates.
"""

import os
import sys
from pathlib import Path
import json
import base64
import struct
from typing import Dict, List, Any, Optional, Tuple
import numpy as np

try:
    import pydicom
    from pydicom.dataset import Dataset
except ImportError:
    print("Error: pydicom library not found. Please install it with:")
    print("pip install pydicom")
    sys.exit(1)


class DicomExtractor:
    """Extract needle positions from UroNav DICOM files."""
    
    def __init__(self, dicom_directory: str = "dicom-study"):
        """
        Initialize the DICOM extractor.
        
        Args:
            dicom_directory: Path to directory containing DICOM files
        """
        self.dicom_directory = Path(dicom_directory)
        self.raw_coordinates = []
        self.meaningful_coordinates = []
        self.metadata = {}
        
    def find_dicom_files(self) -> List[Path]:
        """Find all DICOM files in the directory."""
        dicom_files = []
        
        if not self.dicom_directory.exists():
            raise FileNotFoundError(f"DICOM directory not found: {self.dicom_directory}")
        
        # Search for .dcm files recursively
        for root, dirs, files in os.walk(self.dicom_directory):
            for file in files:
                if file.lower().endswith('.dcm') or file.lower().endswith('.dicom'):
                    dicom_files.append(Path(root) / file)
        
        return dicom_files
    
    def extract_dicom_metadata(self, dicom_file: Path) -> Dict[str, Any]:
        """Extract metadata from a DICOM file."""
        try:
            ds = pydicom.dcmread(str(dicom_file))
            metadata = {}
            
            # Basic DICOM attributes
            basic_attrs = [
                'PatientName', 'PatientID', 'StudyDate', 'StudyTime',
                'Modality', 'Manufacturer', 'SeriesDescription', 'StudyDescription'
            ]
            
            for attr in basic_attrs:
                if hasattr(ds, attr):
                    value = getattr(ds, attr)
                    metadata[attr] = str(value) if value else None
            
            # UroNav specific private tags
            private_tags = {}
            for tag in ds:
                tag_str = f"({tag.tag.group:04x},{tag.tag.element:04x})"
                if tag.tag.group >= 0x4000:  # Private tags start at 0x4000
                    if hasattr(tag, 'value') and tag.value:
                        if isinstance(tag.value, bytes):
                            try:
                                # Try to decode as base64 if it looks like encoded data
                                decoded = base64.b64encode(tag.value).decode('ascii')
                                private_tags[tag_str] = {
                                    'VR': tag.VR,
                                    'value_base64': decoded,
                                    'value_length': len(tag.value)
                                }
                            except:
                                private_tags[tag_str] = {
                                    'VR': tag.VR,
                                    'value_type': 'binary',
                                    'value_length': len(tag.value)
                                }
                        else:
                            private_tags[tag_str] = {
                                'VR': tag.VR,
                                'value': str(tag.value)
                            }
            
            metadata['private_tags'] = private_tags
            return metadata
            
        except Exception as e:
            print(f"Error reading DICOM file {dicom_file}: {e}")
            return {}
    
    def decode_coordinates(self, data_bytes: bytes, description: str) -> List[List[float]]:
        """Try multiple methods to decode coordinate data."""
        coordinates = []
        
        # Method 1: 32-bit floats
        try:
            if len(data_bytes) >= 4 and len(data_bytes) % 4 == 0:
                num_floats = len(data_bytes) // 4
                float_data = struct.unpack(f'<{num_floats}f', data_bytes)
                
                # Group into triplets (x, y, z)
                if num_floats >= 3 and num_floats % 3 == 0:
                    for i in range(0, num_floats, 3):
                        coord = [float_data[i], float_data[i+1], float_data[i+2]]
                        coordinates.append(coord)
                    print(f"Method 1 (32-bit float): Found {len(coordinates)} coordinates from {description}")
                    return coordinates
        except struct.error:
            pass
        
        # Method 2: 64-bit doubles
        try:
            if len(data_bytes) >= 8 and len(data_bytes) % 8 == 0:
                num_doubles = len(data_bytes) // 8
                double_data = struct.unpack(f'<{num_doubles}d', data_bytes)
                
                # Group into triplets (x, y, z)
                if num_doubles >= 3 and num_doubles % 3 == 0:
                    for i in range(0, num_doubles, 3):
                        coord = [double_data[i], double_data[i+1], double_data[i+2]]
                        coordinates.append(coord)
                    print(f"Method 2 (64-bit double): Found {len(coordinates)} coordinates from {description}")
                    return coordinates
        except struct.error:
            pass
        
        # Method 3: 16-bit integers (scaled)
        try:
            if len(data_bytes) >= 2 and len(data_bytes) % 2 == 0:
                num_shorts = len(data_bytes) // 2
                short_data = struct.unpack(f'<{num_shorts}h', data_bytes)
                
                # Scale to reasonable coordinate range
                scaled_data = [x / 10.0 for x in short_data]
                
                # Group into triplets (x, y, z)
                if num_shorts >= 3 and num_shorts % 3 == 0:
                    for i in range(0, num_shorts, 3):
                        coord = [scaled_data[i], scaled_data[i+1], scaled_data[i+2]]
                        coordinates.append(coord)
                    print(f"Method 3 (16-bit scaled): Found {len(coordinates)} coordinates from {description}")
                    return coordinates
        except struct.error:
            pass
        
        print(f"Could not decode coordinates from {description}")
        return []
    
    def decode_uronav_coordinates(self, data_bytes: bytes, description: str) -> List[List[float]]:
        """Specialized decoder for UroNav needle position coordinates."""
        coordinates = []
        
        # UroNav coordinates might be stored in a custom format
        # Try different approaches based on the data size
        
        if len(data_bytes) < 12:
            return []
        
        # Method 1: Try to find coordinate patterns in the binary data
        # Look for sequences of 3 consecutive non-zero values that could be coordinates
        
        # Convert to list of bytes for easier processing
        byte_list = list(data_bytes)
        
        # Try to find coordinate triplets by looking for patterns
        # This is a heuristic approach for UroNav's custom format
        
        # Skip header bytes (first 8 bytes might be metadata)
        start_idx = 8
        
        # Try different byte alignments
        for offset in range(4):
            try:
                coords = []
                for i in range(start_idx + offset, len(byte_list) - 11, 12):
                    # Try to interpret 12 bytes as 3 floats
                    if i + 11 < len(byte_list):
                        float_bytes = bytes(byte_list[i:i+12])
                        try:
                            # Try little-endian 32-bit floats
                            x, y, z = struct.unpack('<fff', float_bytes)
                            
                            # Check if these look like reasonable coordinates
                            if all(-50000 < val < 50000 for val in [x, y, z]):
                                coords.append([x, y, z])
                        except struct.error:
                            continue
                
                if len(coords) > 0:
                    print(f"UroNav method 1 (offset {offset}): Found {len(coords)} coordinates")
                    return coords
                    
            except Exception:
                continue
        
        # Method 2: Try to find coordinates by looking for reasonable value ranges
        # This is more flexible and might catch UroNav's format
        
        try:
            # Try different data interpretations
            for stride in [4, 8, 12]:
                if len(data_bytes) % stride == 0:
                    coords = []
                    for i in range(0, len(data_bytes), stride):
                        if i + stride <= len(data_bytes):
                            chunk = data_bytes[i:i+stride]
                            if stride == 4:
                                # 32-bit value
                                val = struct.unpack('<f', chunk)[0]
                                if -50000 < val < 50000:
                                    coords.append([val, 0, 0])
                            elif stride == 8:
                                # 64-bit value
                                val = struct.unpack('<d', chunk)[0]
                                if -50000 < val < 50000:
                                    coords.append([val, 0, 0])
                            elif stride == 12:
                                # 3x 32-bit values
                                try:
                                    x, y, z = struct.unpack('<fff', chunk)
                                    if all(-50000 < val < 50000 for val in [x, y, z]):
                                        coords.append([x, y, z])
                                except struct.error:
                                    continue
                    
                    if len(coords) > 0:
                        print(f"UroNav method 2 (stride {stride}): Found {len(coords)} coordinates")
                        return coords
                        
        except Exception:
            pass
        
        print(f"Could not decode UroNav coordinates from {description}")
        return []
    
    def extract_needle_positions(self) -> Tuple[List[List[float]], Dict[str, Any]]:
        """Extract needle positions from all DICOM files."""
        dicom_files = self.find_dicom_files()
        all_coordinates = []
        all_metadata = {}
        
        print(f"Found {len(dicom_files)} DICOM files to process")
        
        for dicom_file in dicom_files:
            print(f"\nProcessing: {dicom_file.name}")
            
            metadata = self.extract_dicom_metadata(dicom_file)
            if not metadata:
                continue
            
            file_key = dicom_file.name
            all_metadata[file_key] = metadata
            
            # Look for coordinate data in private tags
            private_tags = metadata.get('private_tags', {})
            
            for tag, tag_data in private_tags.items():
                # Look for coordinate data in private tags - focus on UroNav specific tags
                if 'value_base64' in tag_data and tag_data['value_length'] > 12:
                    try:
                        # Decode base64 data
                        base64_data = tag_data['value_base64']
                        binary_data = base64.b64decode(base64_data)
                        
                        # Special handling for UroNav needle position tag (4203,1001)
                        if tag == '(4203,1001)' and tag_data['value_length'] > 1000:
                            print(f"Processing UroNav needle position data in {tag} ({tag_data['value_length']} bytes)")
                            # Try to extract coordinates with more flexible decoding
                            coordinates = self.decode_uronav_coordinates(binary_data, f"UroNav tag {tag}")
                            if coordinates:
                                all_coordinates.extend(coordinates)
                                print(f"Found {len(coordinates)} needle position coordinates in {tag}")
                        else:
                            # Try standard coordinate extraction
                            coordinates = self.decode_coordinates(binary_data, f"tag {tag}")
                            if coordinates:
                                # For UroNav, we expect smaller coordinate sets (not image data)
                                # Allow coordinates if they're reasonable for needle positions
                                if len(coordinates) < 1000:  # Typical needle position count
                                    all_coordinates.extend(coordinates)
                                    print(f"Found {len(coordinates)} coordinates in {tag}")
                                else:
                                    print(f"Skipping {len(coordinates)} coordinates in {tag} (likely image data)")
                    
                    except Exception as e:
                        print(f"Error decoding tag {tag}: {e}")
        
        self.raw_coordinates = all_coordinates
        self.metadata = all_metadata
        
        return all_coordinates, all_metadata
    
    def filter_meaningful_coordinates(self, threshold: float = 0.1) -> List[List[float]]:
        """Filter out coordinates that are essentially zero or noise."""
        meaningful = []
        
        for coord in self.raw_coordinates:
            # Check if any component has a meaningful value (above threshold)
            if any(abs(x) > threshold for x in coord):
                meaningful.append(coord)
        
        self.meaningful_coordinates = meaningful
        return meaningful
    
    def get_coordinate_statistics(self) -> Dict[str, Any]:
        """Calculate statistics for the extracted coordinates."""
        if not self.meaningful_coordinates:
            return {}
        
        coords_array = np.array(self.meaningful_coordinates)
        
        stats = {
            'total_raw_coordinates': len(self.raw_coordinates),
            'meaningful_coordinates': len(self.meaningful_coordinates),
            'coordinate_ranges': {
                'x_min': float(coords_array[:, 0].min()),
                'x_max': float(coords_array[:, 0].max()),
                'y_min': float(coords_array[:, 1].min()),
                'y_max': float(coords_array[:, 1].max()),
                'z_min': float(coords_array[:, 2].min()),
                'z_max': float(coords_array[:, 2].max())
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
        
        return stats
    
    def save_results(self, output_dir: str = ".") -> Dict[str, str]:
        """Save extraction results to files."""
        output_path = Path(output_dir)
        output_path.mkdir(exist_ok=True)
        
        files_created = {}
        
        # Save raw extraction data
        raw_data = {
            'metadata': self.metadata,
            'raw_coordinates': self.raw_coordinates,
            'meaningful_coordinates': self.meaningful_coordinates,
            'statistics': self.get_coordinate_statistics(),
            'extraction_info': {
                'dicom_directory': str(self.dicom_directory),
                'total_files_processed': len(self.metadata),
                'coordinate_threshold': 0.1
            }
        }
        
        raw_file = output_path / 'needle_extraction_results.json'
        with open(raw_file, 'w') as f:
            json.dump(raw_data, f, indent=2)
        files_created['raw_results'] = str(raw_file)
        
        # Save formatted coordinates
        formatted_coords = []
        for i, coord in enumerate(self.meaningful_coordinates):
            formatted_coords.append({
                'point_index': i + 1,
                'x_mm': round(coord[0], 3),
                'y_mm': round(coord[1], 3),
                'z_mm': round(coord[2], 3)
            })
        
        formatted_data = {
            'summary': {
                'total_points': len(formatted_coords),
                'coordinate_system': 'DICOM Patient Coordinates (mm)',
                'axes': {
                    'x': 'Left/Right (negative=left, positive=right)',
                    'y': 'Anterior/Posterior (negative=anterior, positive=posterior)',
                    'z': 'Superior/Inferior (negative=superior, positive=inferior)'
                }
            },
            'statistics': self.get_coordinate_statistics(),
            'coordinates': formatted_coords
        }
        
        formatted_file = output_path / 'needle_coordinates_formatted.json'
        with open(formatted_file, 'w') as f:
            json.dump(formatted_data, f, indent=2)
        files_created['formatted_coords'] = str(formatted_file)
        
        # Save as CSV
        import pandas as pd
        df = pd.DataFrame(formatted_coords)
        csv_file = output_path / 'needle_coordinates.csv'
        df.to_csv(csv_file, index=False)
        files_created['csv_coords'] = str(csv_file)
        
        return files_created 