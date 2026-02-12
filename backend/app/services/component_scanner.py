"""
Component & Screen Scanner Service
Scans project directories to list available components and screens.
"""
from pathlib import Path
from ..config import settings


class ComponentScanner:
    """Scans project for available UI components and screens"""
    
    def __init__(self):
        self._project_path = Path(settings.project_path)
        self._ui_path = self._project_path / "components" / "ui"
        self._screens_path = self._project_path / "components" / "screens"
        self._app_path = self._project_path / "app"
    
    def get_component_names(self) -> list[str]:
        """List all UI component names from components/ui/"""
        return self._scan_dir(self._ui_path, "components/ui")
    
    def get_screen_names(self) -> list[str]:
        """List all screen names from components/screens/"""
        return self._scan_dir(self._screens_path, "components/screens")
    
    def get_screen_map(self) -> dict[str, str]:
        """
        Return a mapping of screen names to their file paths.
        e.g. {"onboarding": "components/screens/onboarding/index.tsx"}
        """
        result = {}
        try:
            if not self._screens_path.exists():
                return result
            
            for d in sorted(self._screens_path.iterdir()):
                if d.is_dir() and not d.name.startswith("."):
                    # Find the main file (index.tsx or index.ts)
                    index_file = d / "index.tsx"
                    if not index_file.exists():
                        index_file = d / "index.ts"
                    
                    rel_path = str(index_file.relative_to(self._project_path)) if index_file.exists() else f"components/screens/{d.name}/"
                    result[d.name] = rel_path
        except Exception as e:
            print(f"[ComponentScanner] Screen map error: {e}")
        
        return result
    
    def get_route_map(self) -> dict[str, str]:
        """
        Map Expo Router routes to app/ files.
        e.g. {"/" : "app/index.tsx", "/home": "app/(tabs)/home.tsx"}
        """
        result = {}
        try:
            if not self._app_path.exists():
                return result
            
            for f in sorted(self._app_path.rglob("*.tsx")):
                if f.name.startswith("_"):
                    continue  # Skip _layout.tsx
                
                rel = f.relative_to(self._app_path)
                # Build route from file path
                parts = list(rel.parts)
                # Remove .tsx extension
                parts[-1] = parts[-1].replace(".tsx", "")
                # Remove group wrappers like (auth), (tabs)
                parts = [p for p in parts if not (p.startswith("(") and p.endswith(")"))]
                # index → /
                if parts and parts[-1] == "index":
                    parts = parts[:-1]
                
                route = "/" + "/".join(parts)
                result[route] = str(f.relative_to(self._project_path))
        except Exception as e:
            print(f"[ComponentScanner] Route map error: {e}")
        
        return result

    def get_used_components_in_file(self, file_path_str: str) -> list[str]:
        """
        Scan a file to see which UI components from components/ui/ are used.
        Looks for imports from @/components/ui or just occurrences of component names.
        """
        used = []
        try:
            full_path = self._project_path / file_path_str
            if not full_path.exists():
                return []
            
            content = full_path.read_text()
            all_components = self.get_component_names()
            
            for comp in all_components:
                # Look for typical patterns:
                # 1. import ... from '@/components/ui/SomeComponent'
                # 2. import ... from "../ui/SomeComponent"
                # 3. Use of <SomeComponent
                patterns = [
                    f"components/ui/{comp}",
                    f"@/components/ui/{comp}",
                    f"<{comp}"
                ]
                if any(p in content for p in patterns):
                    used.append(comp)
                    
        except Exception as e:
            print(f"[ComponentScanner] Used component scan error: {e}")
        
        return sorted(list(set(used)))

    def get_file_path_for_screen(self, screen_name: str) -> str | None:
        """Helper to get file path for a screen name from the screen map"""
        screen_map = self.get_screen_map()
        return screen_map.get(screen_name)

    def find_possible_screens_by_content(self, keywords: list[str]) -> list[dict[str, any]]:
        """
        Search for given keywords in all screen files AND UI components.
        If a UI component matches, screens using that component get extra score points.
        """
        candidates = {}  # {screen_name: {"name": name, "path": path, "score": score, "components": []}}
        
        try:
            screen_map = self.get_screen_map()
            all_components = self.get_component_names() # Directory names in components/ui
            
            # 1. Search in Screen Files directly
            for name, path in screen_map.items():
                full_path = self._project_path / path
                if not full_path.exists() or not full_path.is_file():
                    continue
                
                content = full_path.read_text()
                content_lower = content.lower()
                
                match_score = 0
                for kw in keywords:
                    kw_lower = kw.lower()
                    if kw_lower in content_lower:
                        # Full sentence/phrase match gets 3 points
                        if kw_lower == content_lower or f" {kw_lower} " in f" {content_lower} ":
                            match_score += 3
                        else:
                            match_score += 1
                
                if match_score > 0:
                    used_components = self.get_used_components_in_file(path)
                    candidates[name] = {
                        "name": name,
                        "path": path,
                        "score": match_score,
                        "components": used_components
                    }

            # 2. Search in UI Components to find Indirect Matches
            # If a keyword is found inside a UI component like 'LingoButton', 
            # we find all screens that use 'LingoButton' and give them +2 score.
            for comp_name in all_components:
                # Find the component file
                comp_dir = self._ui_path / comp_name
                comp_file = comp_dir / "index.tsx"
                if not comp_file.exists():
                    comp_file = comp_dir / "index.ts"
                if not comp_file.exists():
                    comp_file = self._ui_path / f"{comp_name}.tsx"
                
                if not comp_file.exists():
                    continue
                
                comp_content_lower = comp_file.read_text().lower()
                comp_match = any(kw.lower() in comp_content_lower for kw in keywords)
                
                if comp_match:
                    # Find screens using this component
                    for name, path in screen_map.items():
                        screen_full_path = self._project_path / path
                        if not screen_full_path.exists():
                            continue
                        
                        screen_content = screen_full_path.read_text()
                        # Simple check if component is used
                        if f"components/ui/{comp_name}" in screen_content or f"<{comp_name}" in screen_content:
                            if name in candidates:
                                candidates[name]["score"] += 2
                            else:
                                candidates[name] = {
                                    "name": name,
                                    "path": path,
                                    "score": 2,
                                    "components": self.get_used_components_in_file(path)
                                }
            
            # Convert to list and sort
            result_list = list(candidates.values())
            result_list.sort(key=lambda x: x["score"], reverse=True)
            return result_list
            
        except Exception as e:
            print(f"[ComponentScanner] Advanced search error: {e}")
        
        return []
    
    def _scan_dir(self, path: Path, label: str) -> list[str]:
        """Scan directory for subdirectory names"""
        try:
            if not path.exists():
                print(f"[ComponentScanner] {label} not found: {path}")
                return []
            
            items = [
                d.name for d in sorted(path.iterdir())
                if d.is_dir() and not d.name.startswith(".")
            ]
            
            print(f"[ComponentScanner] {label}: {len(items)} items → {', '.join(items)}")
            return items
            
        except Exception as e:
            print(f"[ComponentScanner] Error scanning {label}: {e}")
            return []


# Singleton instance
component_scanner = ComponentScanner()
