# UroNav Needle Position Analysis Tool

A comprehensive Python tool for extracting, processing, and visualizing needle position data from UroNav DICOM files used in prostate biopsy procedures.

## Features

🔍 **DICOM Extraction**: Parse UroNav DICOM files and extract needle position coordinates  
📊 **Data Processing**: Filter, analyze, and format coordinate data with comprehensive statistics  
🎨 **3D Visualization**: Generate professional 3D visualizations and trajectory analysis  
📄 **Multiple Export Formats**: Export data in JSON, CSV, and human-readable report formats  
🧩 **Modular Architecture**: Object-oriented design with separate classes for each functionality  

## Installation

### Prerequisites

- Python 3.8 or higher
- pip package manager

### Install Dependencies

```bash
pip install -r requirements.txt
```

### Required Packages

- `pydicom>=2.4.0` - DICOM file parsing
- `numpy>=1.21.0` - Numerical computations
- `matplotlib>=3.5.0` - 3D visualizations
- `pandas>=1.3.0` - Data manipulation

## Quick Start

### Basic Usage

Run complete analysis with default settings:

```bash
python main.py
```

This will:
1. Extract needle positions from `dicom-study/` directory
2. Process and analyze the coordinates
3. Generate 3D visualizations
4. Save all results to `output/` directory

### Custom Directories

```bash
python main.py --dicom-dir /path/to/dicoms --output-dir /path/to/results
```

### Selective Operations

```bash
# Extract coordinates only
python main.py --extract-only

# Process existing extraction data
python main.py --process-only

# Generate visualizations from processed data
python main.py --visualize-only

# Run silently
python main.py --quiet
```

## Project Structure

```
uronav_read/
├── main.py                          # Main application entry point
├── src/                             # Source code package
│   ├── __init__.py                  # Package initialization
│   ├── dicom_extractor.py          # DICOM extraction class
│   ├── coordinate_processor.py     # Data processing class
│   └── needle_visualizer.py        # Visualization class
├── dicom-study/                     # Input DICOM files directory
├── output/                          # Generated output files
├── requirements.txt                 # Python dependencies
└── README.md                        # This file
```

## Architecture

### Class Overview

#### `DicomExtractor`
- **Purpose**: Extract needle positions from UroNav DICOM files
- **Key Methods**:
  - `extract_needle_positions()` - Main extraction method
  - `filter_meaningful_coordinates()` - Remove noise and zeros
  - `save_results()` - Export extraction data

#### `CoordinateProcessor`
- **Purpose**: Process and analyze extracted coordinates
- **Key Methods**:
  - `filter_coordinates()` - Apply filtering criteria
  - `calculate_statistics()` - Comprehensive statistical analysis
  - `export_all_formats()` - Export in multiple formats

#### `NeedleVisualizer`
- **Purpose**: Create 3D visualizations and trajectory analysis
- **Key Methods**:
  - `create_3d_visualization()` - Generate 3D needle path plot
  - `create_2d_projections()` - Create XY, XZ, YZ projections
  - `create_trajectory_analysis()` - Detailed trajectory plots

#### `UroNavAnalyzer`
- **Purpose**: Orchestrate the complete analysis pipeline
- **Key Methods**:
  - `run_complete_analysis()` - Execute full workflow
  - `run_extraction()`, `run_processing()`, `run_visualization()` - Individual phases

## Output Files

### Data Files
- `needle_extraction_results.json` - Raw extraction data with metadata
- `processed_coordinates.json` - Processed coordinates with statistics
- `processed_coordinates.csv` - Tabular format for spreadsheet analysis
- `processed_analysis_report.txt` - Human-readable summary report
- `complete_analysis_results.json` - Master results file

### Visualizations
- `visualization_path_3d.png` - 3D needle trajectory visualization
- `visualization_path_2d.png` - 2D projections (XY, XZ, YZ views)
- `visualization_trajectory_analysis.png` - Comprehensive trajectory analysis

## Data Format

### Coordinate System
The tool uses DICOM Patient Coordinate System (millimeters):
- **X-axis**: Left/Right (negative=left, positive=right)
- **Y-axis**: Anterior/Posterior (negative=anterior, positive=posterior)  
- **Z-axis**: Superior/Inferior (negative=superior, positive=inferior)

### Example Coordinate Data
```json
{
  "point_index": 1,
  "x_mm": -2337.878,
  "y_mm": 0.000,
  "z_mm": -4.150
}
```

## Advanced Usage

### Programmatic API

```python
from src.dicom_extractor import DicomExtractor
from src.coordinate_processor import CoordinateProcessor
from src.needle_visualizer import NeedleVisualizer

# Extract coordinates
extractor = DicomExtractor("path/to/dicoms")
raw_coords, metadata = extractor.extract_needle_positions()
meaningful_coords = extractor.filter_meaningful_coordinates()

# Process coordinates
processor = CoordinateProcessor(meaningful_coords)
filtered_coords = processor.filter_coordinates()
stats = processor.calculate_statistics()

# Create visualizations
visualizer = NeedleVisualizer(coordinates=processor.formatted_coordinates)
visualizer.create_all_visualizations("output_dir")
```

### Custom Filtering

```python
# Apply custom coordinate range filtering
coordinate_range = {
    'x': (-5000, 5000),  # X-axis range in mm
    'y': (-3000, 3000),  # Y-axis range in mm
    'z': (-3000, 3000)   # Z-axis range in mm
}

processor.filter_coordinates(
    threshold=0.5,  # Minimum coordinate magnitude
    coordinate_range=coordinate_range
)
```

## Technical Details

### DICOM Processing
- Parses UroNav-specific private DICOM tags
- Handles multiple coordinate encoding formats (32-bit float, 64-bit double, 16-bit integer)
- Extracts patient metadata and study information

### Coordinate Analysis
- Statistical analysis including means, ranges, and standard deviations
- Distance analysis for trajectory metrics
- Pattern recognition for movement analysis
- Notable point identification (extremes, start/end points)

### Visualization Features
- 3D trajectory plotting with directional arrows
- Multiple 2D projection views
- Color-coded progression indication
- Professional high-resolution output (300 DPI)

## Troubleshooting

### Common Issues

**Error: "No coordinates found in DICOM files"**
- Ensure DICOM files are from UroNav system
- Check that files contain needle position data in private tags

**Error: "DICOM directory not found"**
- Verify the path to your DICOM files directory
- Use `--dicom-dir` to specify correct path

**Error: "pydicom library not found"**
- Install required dependencies: `pip install -r requirements.txt`

### Performance Tips
- Large DICOM files may take longer to process
- Use `--quiet` flag for batch processing
- Consider processing phases separately for large datasets

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## Data Privacy and Security

### ⚠️ **IMPORTANT: Medical Data Protection**

This tool processes medical DICOM files containing patient information. **NEVER upload medical data to version control or share it publicly.**

#### **Protected Data (Automatically Excluded by .gitignore)**
- ✅ `dicom-study/` - Input DICOM files
- ✅ `output/` - Analysis results and visualizations
- ✅ All `*.dcm`, `*.dicom` files
- ✅ Generated coordinate files and reports

#### **Data Handling Best Practices**
1. **Local Processing Only**: Keep all medical data on secure, local systems
2. **Anonymization**: Remove patient identifiers before any analysis
3. **Institutional Compliance**: Follow your organization's HIPAA/privacy policies
4. **Secure Storage**: Use encrypted storage for sensitive medical data
5. **Access Control**: Limit access to authorized personnel only

#### **What Gets Uploaded to Git**
- ✅ Source code (`main.py`, `src/` classes)
- ✅ Documentation (`README.md`, etc.)
- ✅ Configuration (`requirements.txt`)
- ❌ DICOM files and patient data
- ❌ Analysis outputs and visualizations

## License

This project is provided for educational and research purposes. Please ensure compliance with your institution's policies regarding medical data processing and patient privacy protection.

## Support

For questions, issues, or feature requests, please create an issue in the project repository.

---

*Generated by UroNav Needle Position Analysis Tool* 