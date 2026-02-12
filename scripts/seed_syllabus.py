"""
Seed syllabus data into DynamoDB.
"""
import os
import sys
from pathlib import Path

# Add parent directory to path to import app modules
sys.path.insert(0, str(Path(__file__).parent.parent))

from dotenv import load_dotenv
from app.models.study_plan import Syllabus

# Load environment variables
load_dotenv()


def seed_syllabus():
    """
    Seed the database with syllabus data for various civil engineering subjects.
    """
    # Check if data already exists
    existing = Syllabus.get_all()
    if existing:
        print(f"⚠ Syllabus table already has {len(existing)} entries. Skipping seed.")
        return
    
    # Surveying data
    surveying_data = [
        # Chapter 1: Introduction
        ("Surveying", "1. Introduction", "1.1 Basics", "Fundamentals of Surveying", 8, 1),
        ("Surveying", "1. Introduction", "1.2 Instruments", "Survey Instruments Overview", 7, 2),
        ("Surveying", "1. Introduction", "1.3 Classifications", "Types of Surveys", 6, 3),
        
        # Chapter 2: Chain Surveying
        ("Surveying", "2. Chain Surveying", "2.1 Errors", "Sources of Error in Chaining", 9, 1),
        ("Surveying", "2. Chain Surveying", "2.2 Corrections", "Corrections and Adjustments", 8, 2),
        ("Surveying", "2. Chain Surveying", "2.3 Obstacles", "Chaining Over Obstacles", 7, 3),
        ("Surveying", "2. Chain Surveying", "2.4 Problems", "Chain Surveying Problems", 8, 4),
        
        # Chapter 3: Levelling
        ("Surveying", "3. Levelling", "3.1 Principles", "Principles of Levelling", 9, 1),
        ("Surveying", "3. Levelling", "3.2 Methods", "Levelling Methods", 8, 2),
        ("Surveying", "3. Levelling", "3.3 Reciprocal", "Reciprocal Levelling", 7, 3),
    ]
    
    # RCC data
    rcc_data = [
        # Chapter 1: Materials
        ("RCC", "1. Materials & Concrete", "1.1 Cement", "Cement Types and Properties", 8, 1),
        ("RCC", "1. Materials & Concrete", "1.2 Aggregates", "Fine and Coarse Aggregates", 8, 2),
        ("RCC", "1. Materials & Concrete", "1.3 Mix Design", "Concrete Mix Design Methods", 9, 3),
        
        # Chapter 2: Beams
        ("RCC", "2. Beams", "2.1 Flexure", "Flexural Analysis and Design", 10, 1),
        ("RCC", "2. Beams", "2.2 Shear", "Shear Design and Detailing", 9, 2),
        ("RCC", "2. Beams", "2.3 Deflection", "Deflection Control", 8, 3),
        ("RCC", "2. Beams", "2.4 Torsion", "Torsional Members", 7, 4),
        
        # Chapter 3: Columns
        ("RCC", "3. Columns", "3.1 Types", "Types of Columns", 8, 1),
        ("RCC", "3. Columns", "3.2 Design", "Column Design and Capacity", 9, 2),
        ("RCC", "3. Columns", "3.3 Slenderness", "Slenderness Effects", 8, 3),
    ]
    
    # SOM (Strength of Materials) data
    som_data = [
        # Chapter 1: Stress & Strain
        ("SOM", "1. Stress & Strain", "1.1 Basic Concepts", "Types of Stresses and Strains", 9, 1),
        ("SOM", "1. Stress & Strain", "1.2 Hooke's Law", "Stress-Strain Relationships", 8, 2),
        ("SOM", "1. Stress & Strain", "1.3 Poisson's Ratio", "Lateral and Longitudinal Strains", 7, 3),
        ("SOM", "1. Stress & Strain", "1.4 Elastic Constants", "Relations Between Elastic Constants", 8, 4),
        
        # Chapter 2: Bending Moment
        ("SOM", "2. Bending Moment", "2.1 SFD & BMD", "Shear Force and Bending Moment Diagrams", 10, 1),
        ("SOM", "2. Bending Moment", "2.2 Theory of Bending", "Bending Equation and Assumptions", 9, 2),
        ("SOM", "2. Bending Moment", "2.3 Shear Stress", "Shear Stress Distribution in Beams", 8, 3),
        
        # Chapter 3: Torsion
        ("SOM", "3. Torsion", "3.1 Theory", "Theory of Pure Torsion", 8, 1),
        ("SOM", "3. Torsion", "3.2 Shafts", "Design of Circular Shafts", 9, 2),
        ("SOM", "3. Torsion", "3.3 Combined Stresses", "Combined Bending and Torsion", 8, 3),
    ]
    
    # Steel Structure data
    steel_data = [
        # Chapter 1: Properties
        ("Steel Structure", "1. Steel Properties", "1.1 Material", "Properties of Structural Steel", 8, 1),
        ("Steel Structure", "1. Steel Properties", "1.2 Sections", "Steel Sections and Shapes", 7, 2),
        ("Steel Structure", "1. Steel Properties", "1.3 Connections", "Types of Steel Connections", 8, 3),
        
        # Chapter 2: Tension Members
        ("Steel Structure", "2. Tension Members", "2.1 Design", "Design of Tension Members", 9, 1),
        ("Steel Structure", "2. Tension Members", "2.2 Net Area", "Effective Net Area Calculation", 8, 2),
        ("Steel Structure", "2. Tension Members", "2.3 Lug Angles", "Design of Lug Angles", 7, 3),
        
        # Chapter 3: Compression Members
        ("Steel Structure", "3. Compression Members", "3.1 Columns", "Column Design and Buckling", 9, 1),
        ("Steel Structure", "3. Compression Members", "3.2 Built-up Sections", "Built-up Column Members", 8, 2),
        ("Steel Structure", "3. Compression Members", "3.3 Lacing", "Lacing and Battening", 7, 3),
    ]
    
    # Hydrology data
    hydrology_data = [
        # Chapter 1: Hydrologic Cycle
        ("Hydrology", "1. Hydrologic Cycle", "1.1 Introduction", "Water Cycle and Components", 8, 1),
        ("Hydrology", "1. Hydrologic Cycle", "1.2 Precipitation", "Forms and Measurement of Precipitation", 9, 2),
        ("Hydrology", "1. Hydrologic Cycle", "1.3 Evaporation", "Evaporation and Evapotranspiration", 7, 3),
        
        # Chapter 2: Runoff
        ("Hydrology", "2. Runoff", "2.1 Components", "Runoff Components and Factors", 9, 1),
        ("Hydrology", "2. Runoff", "2.2 Rational Method", "Rational Method for Peak Flow", 8, 2),
        ("Hydrology", "2. Runoff", "2.3 Unit Hydrograph", "Unit Hydrograph Theory", 9, 3),
        ("Hydrology", "2. Runoff", "2.4 S-Curve", "S-Curve Hydrograph", 7, 4),
        
        # Chapter 3: Floods
        ("Hydrology", "3. Floods", "3.1 Frequency Analysis", "Flood Frequency Analysis", 8, 1),
        ("Hydrology", "3. Floods", "3.2 Routing", "Flood Routing Methods", 9, 2),
        ("Hydrology", "3. Floods", "3.3 Control", "Flood Control Measures", 7, 3),
    ]
    
    # Hydraulics data
    hydraulics_data = [
        # Chapter 1: Fluid Properties
        ("Hydraulics", "1. Fluid Properties", "1.1 Density", "Density and Specific Gravity", 7, 1),
        ("Hydraulics", "1. Fluid Properties", "1.2 Viscosity", "Dynamic and Kinematic Viscosity", 8, 2),
        ("Hydraulics", "1. Fluid Properties", "1.3 Pressure", "Fluid Pressure and Pascal's Law", 8, 3),
        
        # Chapter 2: Flow Measurements
        ("Hydraulics", "2. Flow Measurements", "2.1 Venturimeter", "Venturimeter and Applications", 9, 1),
        ("Hydraulics", "2. Flow Measurements", "2.2 Orifice", "Orifice Meter and Discharge", 8, 2),
        ("Hydraulics", "2. Flow Measurements", "2.3 Weirs", "Types of Weirs and Notches", 9, 3),
        
        # Chapter 3: Open Channel Flow
        ("Hydraulics", "3. Open Channel Flow", "3.1 Uniform Flow", "Uniform Flow Equations", 8, 1),
        ("Hydraulics", "3. Open Channel Flow", "3.2 Critical Flow", "Critical Depth and Energy", 9, 2),
        ("Hydraulics", "3. Open Channel Flow", "3.3 Hydraulic Jump", "Hydraulic Jump Analysis", 8, 3),
        ("Hydraulics", "3. Open Channel Flow", "3.4 GVF", "Gradually Varied Flow", 7, 4),
    ]
    
    # Geotechnical Engineering data
    geotech_data = [
        # Chapter 1: Soil Properties
        ("Geotechnical", "1. Soil Properties", "1.1 Classification", "Soil Classification Systems", 8, 1),
        ("Geotechnical", "1. Soil Properties", "1.2 Index Properties", "Index Properties of Soil", 8, 2),
        ("Geotechnical", "1. Soil Properties", "1.3 Compaction", "Soil Compaction Theory", 9, 3),
        
        # Chapter 2: Permeability
        ("Geotechnical", "2. Permeability", "2.1 Darcy's Law", "Darcy's Law and Coefficient", 9, 1),
        ("Geotechnical", "2. Permeability", "2.2 Seepage", "Seepage Analysis and Flow Nets", 8, 2),
        ("Geotechnical", "2. Permeability", "2.3 Capillarity", "Capillary Rise in Soils", 7, 3),
        
        # Chapter 3: Shear Strength
        ("Geotechnical", "3. Shear Strength", "3.1 Mohr-Coulomb", "Mohr-Coulomb Failure Criteria", 9, 1),
        ("Geotechnical", "3. Shear Strength", "3.2 Tests", "Direct Shear and Triaxial Tests", 9, 2),
        ("Geotechnical", "3. Shear Strength", "3.3 Stability", "Slope Stability Analysis", 8, 3),
    ]
    
    # Combine all data
    all_data = (
        surveying_data + rcc_data + som_data + steel_data + 
        hydrology_data + hydraulics_data + geotech_data
    )
    
    print(f"📝 Seeding {len(all_data)} syllabus entries...")
    
    created_count = 0
    failed_count = 0
    
    for subject, chapter, section, title, weightage, order_no in all_data:
        try:
            Syllabus.create(
                subject=subject,
                chapter=chapter,
                section=section,
                title=title,
                weightage=weightage,
                order_no=order_no
            )
            created_count += 1
            print(f"  ✓ Created: {subject} - {section}")
        except Exception as e:
            failed_count += 1
            print(f"  ✗ Failed: {subject} - {section}: {e}")
    
    print(f"\n✅ Seeding complete!")
    print(f"   Created: {created_count}")
    print(f"   Failed: {failed_count}")


if __name__ == '__main__':
    seed_syllabus()
