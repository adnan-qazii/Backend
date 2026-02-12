from fastapi import APIRouter, Depends, HTTPException
from app.utils.deps import get_current_user
from pathlib import Path
import re

router = APIRouter()

# Base path for notes  
NOTES_BASE_PATH = Path(__file__).parent.parent.parent.parent / "frontend" / "src" / "public" / "notes"

def get_chapter_name(folder_name: str) -> str:
    """Extract clean chapter name from folder name"""
    return re.sub(r'^\d+_', '', folder_name).replace('_', ' ')

def parse_section_file(filename: str) -> dict:
    """Parse section filename to extract metadata"""
    # Try pattern with Part number first
    match = re.match(r'Chapter-(\d+)-(.+?)-Part-(\d+)-(.+)\.html', filename)
    if match:
        chapter_num, topic, part_num, section_name = match.groups()
        return {
            "id": f"part-{part_num}",
            "partNumber": int(part_num),
            "name": section_name.replace('-', ' '),
            "file": filename
        }
    
    # Try pattern without Part number (single file chapters)
    match = re.match(r'Chapter-(\d+)-(.+)\.html', filename)
    if match:
        chapter_num, topic = match.groups()
        return {
            "id": "part-1",
            "partNumber": 1,
            "name": topic.replace('-', ' '),
            "file": filename
        }
    
    return None

@router.get("/subjects")
def get_notes_subjects(current_user: dict = Depends(get_current_user)):
    """Get all available study subjects with chapters and sections"""
    subjects = []
    
    bmc_path = NOTES_BASE_PATH / "BMC"
    
    if not bmc_path.exists():
        raise HTTPException(status_code=404, detail="Notes directory not found")
    
    chapters = []
    
    # Special case: Introduction (standalone file)
    intro_file = bmc_path / "bmc-introduction.html"
    if intro_file.exists():
        chapters.append({
            "id": "introduction",
            "chapterNumber": 0,
            "name": "Introduction",
            "isStandalone": True,
            "file": "bmc-introduction.html",
            "sections": []
        })
    
    # Scan chapter folders
    for item in sorted(bmc_path.iterdir()):
        if item.is_dir():
            chapter_num_match = re.match(r'^(\d+)_', item.name)
            chapter_num = int(chapter_num_match.group(1)) if chapter_num_match else 99
            
            chapter_name = get_chapter_name(item.name)
            sections = []
            
            # Scan section files in the chapter folder
            for section_file in sorted(item.iterdir()):
                if section_file.suffix == '.html':
                    section_data = parse_section_file(section_file.name)
                    if section_data:
                        sections.append(section_data)
            
            sections.sort(key=lambda x: x['partNumber'])
            
            chapters.append({
                "id": item.name.lower(),
                "chapterNumber": chapter_num,
                "name": chapter_name,
                "folder": item.name,
                "isStandalone": False,
                "sections": sections
            })
    
    chapters.sort(key=lambda x: x['chapterNumber'])
    
    subjects.append({
        "id": "bmc",
        "name": "Building Materials and Construction",
        "code": "BMC",
        "chapters": chapters
    })
    
    return {"subjects": subjects}