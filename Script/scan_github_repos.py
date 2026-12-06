#!/usr/bin/env python3
"""
GitHub Repository Scanner
Scans the ./Github directory and creates a list of repositories with one-line descriptions.
"""

import os
import json
from pathlib import Path
from typing import Dict, List, Optional


class RepoScanner:
    def __init__(self, github_dir: str = "./Github"):
        self.github_dir = Path(github_dir).resolve()
        self.repos = []
        
    def scan(self) -> List[Dict]:
        """Scan the Github directory for repositories."""
        if not self.github_dir.exists():
            print(f"ERROR: Directory {self.github_dir} does not exist!")
            return []
            
        for item in sorted(self.github_dir.iterdir()):
            if item.is_dir() and not item.name.startswith('.'):
                repo_info = self.analyze_repo(item)
                if repo_info:
                    self.repos.append(repo_info)
                    
        return self.repos
    
    def analyze_repo(self, repo_path: Path) -> Optional[Dict]:
        """Analyze a single repository and extract description."""
        repo_name = repo_path.name
        
        # Try to find README
        readme_path = self.find_readme(repo_path)
        description = self.extract_description(readme_path, repo_name)
        
        # Check for git repository
        has_git = (repo_path / ".git").exists()
        
        # Get basic stats (limit depth to avoid hanging on huge repos)
        file_count = 0
        dir_count = 0
        try:
            for item in repo_path.rglob('*'):
                if item.is_file():
                    file_count += 1
                elif item.is_dir():
                    dir_count += 1
                # Limit to prevent hanging on massive repos
                if file_count + dir_count > 5000:
                    break
        except Exception:
            pass
        
        # Detect primary language/type (quick scan, limited)
        repo_type = self.detect_repo_type(repo_path)
        
        return {
            "name": repo_name,
            "path": str(repo_path.relative_to(self.github_dir)),
            "description": description,
            "type": repo_type,
            "file_count": file_count,
            "dir_count": dir_count,
            "has_readme": readme_path is not None,
            "has_git": has_git
        }
    
    def find_readme(self, repo_path: Path) -> Optional[Path]:
        """Find README file in repository."""
        for pattern in ['README.md', 'README.txt', 'README.rst', 'README', 'readme.md', 'readme.txt']:
            readme = repo_path / pattern
            if readme.exists():
                return readme
        return None
    
    def extract_description(self, readme_path: Optional[Path], repo_name: str) -> str:
        """Extract a detailed description from README or infer from repo name (3x length)."""
        if readme_path and readme_path.exists():
            try:
                content = readme_path.read_text(encoding='utf-8', errors='ignore')
                # Get first few meaningful lines after title
                lines = content.split('\n')
                description_parts = []
                for line in lines:
                    line = line.strip()
                    # Skip headers, badges, empty lines, images, HTML, markdown links, tables
                    if (line and 
                        not line.startswith('#') and 
                        not line.startswith('![') and 
                        not line.startswith('[') and 
                        not line.startswith('<') and
                        not line.startswith('*') and
                        not line.startswith('>') and
                        not line.startswith('|') and
                        not line.startswith('---') and
                        not line.startswith('===') and
                        'href=' not in line and
                        'src=' not in line and
                        len(line) > 20):
                        description_parts.append(line)
                        # Collect up to 3 good lines for 3x length
                        if len(description_parts) >= 3:
                            break
                
                if description_parts:
                    full_desc = ' '.join(description_parts)
                    # Allow 3x length (450 chars)
                    if len(full_desc) > 450:
                        full_desc = full_desc[:447] + "..."
                    return full_desc
            except Exception:
                pass
        
        # Fallback: infer from repo name (also 3x detailed)
        return self.infer_description_from_name(repo_name)
    
    def infer_description_from_name(self, repo_name: str) -> str:
        """Return simple fallback when no README is found."""
        return f"No README file found for {repo_name}."
    
    def detect_repo_type(self, repo_path: Path) -> str:
        """Detect primary language/type of repository (fast scan)."""
        extensions = {}
        file_limit = 2000
        count = 0
        
        for file_path in repo_path.rglob('*'):
            if file_path.is_file():
                ext = file_path.suffix.lower()
                if ext:
                    extensions[ext] = extensions.get(ext, 0) + 1
                count += 1
                if count >= file_limit:
                    break
        
        if not extensions:
            return "Unknown"
            
        # Primary language detection
        lang_map = {
            '.py': 'Python', '.js': 'JavaScript', '.ts': 'TypeScript',
            '.c': 'C', '.h': 'C', '.cpp': 'C++', '.hpp': 'C++',
            '.rs': 'Rust', '.go': 'Go', '.java': 'Java',
            '.cs': 'C#', '.php': 'PHP', '.rb': 'Ruby',
            '.sh': 'Shell', '.bat': 'Batch', '.ps1': 'PowerShell',
            '.md': 'Markdown', '.txt': 'Text', '.json': 'JSON',
            '.yaml': 'YAML', '.yml': 'YAML', '.toml': 'TOML',
            '.html': 'HTML', '.css': 'CSS', '.scss': 'SCSS',
            '.ipynb': 'Jupyter', '.ino': 'Arduino',
            '.sln': 'C#', '.csproj': 'C#', '.vbproj': 'VB.NET',
            '.gradle': 'Gradle', '.maven': 'Maven',
            '.dockerfile': 'Docker', '.dockerignore': 'Docker',
        }
        
        # Count by language
        lang_counts = {}
        for ext, count in extensions.items():
            lang = lang_map.get(ext, 'Other')
            lang_counts[lang] = lang_counts.get(lang, 0) + count
            
        if not lang_counts:
            return "Mixed"
            
        primary = max(lang_counts, key=lang_counts.get)
        return primary
    

    
    def export_json(self, output_path: str):
        """Export repository list to JSON."""
        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(self.repos, f, indent=2, ensure_ascii=False)
        print(f"\nExported to: {output_path}")
    



def main():
    # Get project root (parent of Script directory)
    project_root = Path(__file__).parent.parent
    github_dir = project_root / "Github"
    scanner = RepoScanner(str(github_dir))
    repos = scanner.scan()
    
    if not repos:
        print("No repositories found!")
        return
    
    # Export to Script directory (same directory as this script) - JSON only
    script_dir = Path(__file__).parent
    script_dir.mkdir(exist_ok=True)
    
    scanner.export_json(script_dir / "github_repos.json")
    
    print(f"Scanned {len(repos)} repositories. JSON exported to {script_dir / 'github_repos.json'}")


if __name__ == "__main__":
    main()