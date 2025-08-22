#!/usr/bin/env python3
"""
UroNav Needle Position Analysis - Main Application
Orchestrates DICOM extraction, coordinate processing, and visualization.
"""

import sys
import argparse
from pathlib import Path
from typing import Optional, Dict, Any
import json

# Import our custom classes
from src.dicom_extractor import DicomExtractor
from src.coordinate_processor import CoordinateProcessor
from src.needle_visualizer import NeedleVisualizer


class UroNavAnalyzer:
    """Main orchestrator class for UroNav needle position analysis."""
    
    def __init__(self, dicom_directory: str = "dicom-study", output_directory: str = "output"):
        """
        Initialize the UroNav analyzer.
        
        Args:
            dicom_directory: Path to DICOM files
            output_directory: Path for output files
        """
        self.dicom_directory = Path(dicom_directory)
        self.output_directory = Path(output_directory)
        self.output_directory.mkdir(exist_ok=True)
        
        # Initialize components
        self.extractor = DicomExtractor(str(self.dicom_directory))
        self.processor = CoordinateProcessor()
        self.visualizer = None
        
        # Results storage
        self.extraction_results = {}
        self.processing_results = {}
        self.visualization_results = {}
        
    def run_extraction(self, verbose: bool = True) -> Dict[str, Any]:
        """
        Run DICOM extraction to get needle positions.
        
        Args:
            verbose: Whether to print progress messages
            
        Returns:
            Dictionary with extraction results
        """
        if verbose:
            print("🔍 Starting DICOM extraction...")
            print(f"   Source directory: {self.dicom_directory}")
        
        try:
            # Extract coordinates and metadata
            raw_coordinates, metadata = self.extractor.extract_needle_positions()
            
            if not raw_coordinates:
                raise ValueError("No coordinates found in DICOM files")
            
            # Filter meaningful coordinates
            meaningful_coords = self.extractor.filter_meaningful_coordinates()
            
            # Get statistics
            stats = self.extractor.get_coordinate_statistics()
            
            # Save extraction results
            extraction_files = self.extractor.save_results(str(self.output_directory))
            
            self.extraction_results = {
                'raw_coordinates': raw_coordinates,
                'meaningful_coordinates': meaningful_coords,
                'metadata': metadata,
                'statistics': stats,
                'files_created': extraction_files
            }
            
            if verbose:
                print(f"✅ Extraction complete:")
                print(f"   Raw coordinates: {len(raw_coordinates)}")
                print(f"   Meaningful coordinates: {len(meaningful_coords)}")
                print(f"   Files created: {len(extraction_files)}")
            
            return self.extraction_results
            
        except Exception as e:
            print(f"❌ Extraction failed: {e}")
            raise
    
    def run_processing(self, verbose: bool = True) -> Dict[str, Any]:
        """
        Run coordinate processing and analysis.
        
        Args:
            verbose: Whether to print progress messages
            
        Returns:
            Dictionary with processing results
        """
        if verbose:
            print("\n📊 Starting coordinate processing...")
        
        try:
            # Load coordinates from extraction results
            if not self.extraction_results:
                raise ValueError("No extraction results available. Run extraction first.")
            
            coordinates = self.extraction_results['meaningful_coordinates']
            self.processor.load_coordinates(coordinates)
            
            # Filter and format coordinates
            filtered_coords = self.processor.filter_coordinates()
            formatted_coords = self.processor.format_coordinates()
            
            # Calculate comprehensive statistics
            stats = self.processor.calculate_statistics()
            
            # Get notable points
            notable_points = self.processor.get_notable_points()
            
            # Export in all formats
            export_files = self.processor.export_all_formats(
                str(self.output_directory), prefix="processed"
            )
            
            self.processing_results = {
                'filtered_coordinates': filtered_coords,
                'formatted_coordinates': formatted_coords,
                'statistics': stats,
                'notable_points': notable_points,
                'files_created': export_files
            }
            
            if verbose:
                print(f"✅ Processing complete:")
                print(f"   Filtered coordinates: {len(filtered_coords)}")
                print(f"   Notable points: {len(notable_points)}")
                print(f"   Files created: {len(export_files)}")
            
            return self.processing_results
            
        except Exception as e:
            print(f"❌ Processing failed: {e}")
            raise
    
    def run_visualization(self, verbose: bool = True) -> Dict[str, Any]:
        """
        Run 3D visualization generation.
        
        Args:
            verbose: Whether to print progress messages
            
        Returns:
            Dictionary with visualization results
        """
        if verbose:
            print("\n🎨 Starting visualization generation...")
        
        try:
            # Initialize visualizer with processed coordinates
            if not self.processing_results:
                raise ValueError("No processing results available. Run processing first.")
            
            coordinates = self.processing_results['formatted_coordinates']
            self.visualizer = NeedleVisualizer(coordinates=coordinates)
            
            # Create all visualizations
            viz_files = self.visualizer.create_all_visualizations(
                str(self.output_directory), prefix="visualization"
            )
            
            # Get trajectory statistics
            trajectory_stats = self.visualizer.get_trajectory_statistics()
            
            self.visualization_results = {
                'files_created': viz_files,
                'trajectory_statistics': trajectory_stats
            }
            
            if verbose:
                print(f"✅ Visualization complete:")
                print(f"   Files created: {len(viz_files)}")
                for viz_type, file_path in viz_files.items():
                    print(f"     {viz_type}: {Path(file_path).name}")
            
            return self.visualization_results
            
        except Exception as e:
            print(f"❌ Visualization failed: {e}")
            raise
    
    def run_complete_analysis(self, verbose: bool = True) -> Dict[str, Any]:
        """
        Run the complete analysis pipeline.
        
        Args:
            verbose: Whether to print progress messages
            
        Returns:
            Dictionary with all results
        """
        if verbose:
            print("🚀 Starting complete UroNav needle position analysis...")
            print("=" * 60)
        
        try:
            # Run all phases
            extraction_results = self.run_extraction(verbose)
            processing_results = self.run_processing(verbose)
            visualization_results = self.run_visualization(verbose)
            
            # Create comprehensive summary
            summary = self.create_analysis_summary()
            
            # Save master results file
            master_results = {
                'analysis_summary': summary,
                'extraction_results': extraction_results,
                'processing_results': processing_results,
                'visualization_results': visualization_results
            }
            
            master_file = self.output_directory / "complete_analysis_results.json"
            with open(master_file, 'w') as f:
                json.dump(master_results, f, indent=2)
            
            if verbose:
                print("\n" + "=" * 60)
                print("🎯 Complete analysis finished successfully!")
                print(f"📁 Output directory: {self.output_directory}")
                print(f"📄 Master results: {master_file.name}")
                self.print_summary(summary)
            
            return master_results
            
        except Exception as e:
            print(f"❌ Complete analysis failed: {e}")
            raise
    
    def create_analysis_summary(self) -> Dict[str, Any]:
        """Create a comprehensive analysis summary."""
        summary = {}
        
        if self.extraction_results:
            summary['extraction'] = {
                'total_dicom_files': len(self.extraction_results['metadata']),
                'raw_coordinates_found': len(self.extraction_results['raw_coordinates']),
                'meaningful_coordinates': len(self.extraction_results['meaningful_coordinates'])
            }
        
        if self.processing_results:
            stats = self.processing_results['statistics']
            summary['coordinate_analysis'] = {
                'coordinate_ranges': stats.get('coordinate_ranges', {}),
                'spatial_volume_mm3': stats.get('spatial_analysis', {}).get('bounding_box_volume_mm3', 0),
                'total_path_length_mm': stats.get('distance_analysis', {}).get('total_path_length_mm', 0),
                'notable_points_count': len(self.processing_results['notable_points'])
            }
        
        if self.visualization_results:
            summary['visualization'] = {
                'files_generated': len(self.visualization_results['files_created']),
                'trajectory_stats': self.visualization_results['trajectory_statistics']
            }
        
        # Patient information from metadata
        if self.extraction_results and self.extraction_results['metadata']:
            first_file_metadata = list(self.extraction_results['metadata'].values())[0]
            summary['patient_info'] = {
                'patient_name': first_file_metadata.get('PatientName'),
                'patient_id': first_file_metadata.get('PatientID'),
                'study_date': first_file_metadata.get('StudyDate'),
                'study_time': first_file_metadata.get('StudyTime'),
                'modality': first_file_metadata.get('Modality'),
                'manufacturer': first_file_metadata.get('Manufacturer')
            }
        
        return summary
    
    def print_summary(self, summary: Dict[str, Any]) -> None:
        """Print a formatted summary to console."""
        print("\n📋 ANALYSIS SUMMARY")
        print("-" * 30)
        
        if 'patient_info' in summary:
            patient = summary['patient_info']
            print(f"Patient: {patient.get('patient_name', 'Unknown')}")
            print(f"Study Date: {patient.get('study_date', 'Unknown')}")
            print(f"Modality: {patient.get('modality', 'Unknown')}")
        
        if 'extraction' in summary:
            ext = summary['extraction']
            print(f"Coordinates: {ext['meaningful_coordinates']} meaningful points")
        
        if 'coordinate_analysis' in summary:
            analysis = summary['coordinate_analysis']
            print(f"Path Length: {analysis.get('total_path_length_mm', 0):.1f} mm")
            print(f"Spatial Volume: {analysis.get('spatial_volume_mm3', 0):.1f} mm³")
        
        if 'visualization' in summary:
            viz = summary['visualization']
            print(f"Visualizations: {viz['files_generated']} files created")


def main():
    """Main entry point for the application."""
    parser = argparse.ArgumentParser(
        description="UroNav Needle Position Analysis Tool",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                           # Run with default settings
  python main.py --dicom-dir my-dicoms     # Specify DICOM directory
  python main.py --output-dir results      # Specify output directory
  python main.py --extract-only            # Run extraction only
  python main.py --visualize-only          # Run visualization only (requires existing data)
  python main.py --quiet                   # Run silently
        """
    )
    
    parser.add_argument(
        '--dicom-dir', '-d',
        type=str,
        default='dicom-study',
        help='Directory containing DICOM files (default: dicom-study)'
    )
    
    parser.add_argument(
        '--output-dir', '-o',
        type=str,
        default='output',
        help='Output directory for results (default: output)'
    )
    
    parser.add_argument(
        '--extract-only',
        action='store_true',
        help='Run extraction only'
    )
    
    parser.add_argument(
        '--process-only',
        action='store_true',
        help='Run processing only (requires existing extraction data)'
    )
    
    parser.add_argument(
        '--visualize-only',
        action='store_true',
        help='Run visualization only (requires existing processed data)'
    )
    
    parser.add_argument(
        '--quiet', '-q',
        action='store_true',
        help='Run silently (minimal output)'
    )
    
    args = parser.parse_args()
    
    # Validate arguments
    if not Path(args.dicom_dir).exists() and not (args.process_only or args.visualize_only):
        print(f"❌ Error: DICOM directory '{args.dicom_dir}' does not exist")
        sys.exit(1)
    
    try:
        # Initialize analyzer
        analyzer = UroNavAnalyzer(args.dicom_dir, args.output_dir)
        verbose = not args.quiet
        
        # Run requested operations
        if args.extract_only:
            analyzer.run_extraction(verbose)
        elif args.process_only:
            # Load existing extraction data
            extraction_file = Path(args.output_dir) / "needle_extraction_results.json"
            if not extraction_file.exists():
                print("❌ Error: No extraction results found. Run extraction first.")
                sys.exit(1)
            
            with open(extraction_file, 'r') as f:
                data = json.load(f)
            analyzer.extraction_results = {
                'meaningful_coordinates': data['meaningful_coordinates']
            }
            analyzer.run_processing(verbose)
            
        elif args.visualize_only:
            # Load existing processed data
            processed_file = Path(args.output_dir) / "processed_coordinates.json"
            if not processed_file.exists():
                print("❌ Error: No processed coordinates found. Run processing first.")
                sys.exit(1)
            
            with open(processed_file, 'r') as f:
                data = json.load(f)
            analyzer.processing_results = {
                'formatted_coordinates': data['coordinates']
            }
            analyzer.run_visualization(verbose)
            
        else:
            # Run complete analysis
            analyzer.run_complete_analysis(verbose)
        
        if verbose:
            print(f"\n✨ Analysis completed successfully!")
            print(f"📁 Check the '{args.output_dir}' directory for all output files.")
    
    except KeyboardInterrupt:
        print("\n⚠️  Analysis interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Analysis failed: {e}")
        if not args.quiet:
            import traceback
            traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main() 