"""
Style Enforcer - Auto-fixes style violations in generated code
Enforces lemo-code-first and Kisalora 2.5D style guides
"""
import re
from typing import Dict, List, Tuple, Optional
from dataclasses import dataclass


# ============================================================
# LEMO-CODE-FIRST STYLE TOKENS
# ============================================================

LEMO_STYLE = {
    "colors": {
        "bg": "var(--bg, #0d1117)",
        "bg_elevated": "var(--bg-elevated, #161b22)",
        "card": "var(--card, #161b22)",
        "border": "var(--border, #30363d)",
        "accent": "var(--accent, #FFD43B)",
        "accent_hover": "var(--accent-hover, #d29922)",
        "text": "var(--text, #e6edf3)",
        "text_muted": "var(--text-muted, #8b949e)",
        "success": "var(--success, #3fb950)",
        "error": "var(--error, #f85149)",
        "info": "var(--info, #58a6ff)",
        "purple": "var(--purple, #a371f7)",
    },
    "fonts": {
        "mono": "var(--font-mono, 'JetBrains Mono', monospace)",
        "sans": "var(--font-sans, system-ui, sans-serif)",
        "weights": {
            "normal": "400",
            "medium": "500",
            "bold": "700"
        }
    },
    "spacing": {
        "base": "var(--space-1, 8px)",
        "scale": {
            "0": "0",
            "1": "var(--space-1, 8px)",
            "2": "var(--space-2, 16px)",
            "3": "var(--space-3, 24px)",
            "4": "var(--space-4, 32px)",
            "5": "var(--space-5, 48px)",
            "6": "var(--space-6, 64px)",
            "8": "var(--space-8, 128px)"
        }
    },
    "border_radius": {
        "sm": "var(--radius-sm, 4px)",
        "md": "var(--radius-md, 8px)",
        "lg": "var(--radius-lg, 12px)",
        "full": "var(--radius-full, 9999px)"
    },
    "animation": {
        "easing": "var(--ease-out-expo, cubic-bezier(0.19, 1, 0.22, 1))",
        "easing_spring": "var(--ease-spring, cubic-bezier(0.34, 1.56, 0.64, 1))",
        "duration_fast": "var(--duration-fast, 150ms)",
        "duration_normal": "var(--duration-normal, 300ms)",
        "duration_slow": "var(--duration-slow, 500ms)"
    },
    "safe_zones": {
        "horizontal": "10%",  # 10% from left/right
        "vertical": "15%",    # 15% from top/bottom
        "caption_bottom": "15%"
    }
}


# ============================================================
# KISALORA 2.5D STYLE TOKENS
# ============================================================

KISALORA_STYLE = {
    "canvas": {
        "width": 1080,
        "height": 1920,
        "fps": 30
    },
    "character": {
        "outline_width": 3,
        "outline_color": "#000000",
        "eye_style": "led",
        "joint_segments": 3
    },
    "world": {
        "ground_plane": True,
        "shadows": True,
        "reflections": True,
        "lens_effects": True
    },
    "lighting": {
        "key": "directional",
        "fill": "hemisphere",
        "rim": True,
        "special_shots": ["reflective-floor", "glowing-air", "night-lamps"]
    },
    "camera": {
        "default_fov": 50,
        "min_shot_duration": 2.0,
        "max_shots_per_minute": 30
    }
}


@dataclass
class StyleViolation:
    rule: str
    message: str
    line: int
    severity: str  # "error" | "warning" | "info"
    fix: Optional[str] = None


class StyleEnforcer:
    """Enforces style guide on generated code"""
    
    def __init__(self, pipeline: str = "code_first"):
        self.pipeline = pipeline
        self.style = LEMO_STYLE if pipeline == "code_first" else KISALORA_STYLE
    
    def check(self, code: str) -> List[StyleViolation]:
        """Check code for style violations"""
        violations = []
        lines = code.split('\n')
        
        if self.pipeline == "code_first":
            violations.extend(self._check_typescript(lines))
            violations.extend(self._check_colors(lines))
            violations.extend(self._check_fonts(lines))
            violations.extend(self._check_animation(lines))
            violations.extend(self._check_spacing(lines))
            violations.extend(self._check_safe_zones(lines))
            violations.extend(self._check_imports(lines))
        
        return violations
    
    def _check_typescript(self, lines: List[str]) -> List[StyleViolation]:
        """Check TypeScript best practices"""
        violations = []
        for i, line in enumerate(lines):
            # any type usage
            if ': any' in line and '// @ts-ignore' not in line:
                violations.append(StyleViolation(
                    rule="no-explicit-any",
                    message="Explicit 'any' type - use proper typing",
                    line=i + 1,
                    severity="warning",
                    fix="Replace with specific type or generic"
                ))
            
            # console.log
            if 'console.log' in line:
                violations.append(StyleViolation(
                    rule="no-console",
                    message="console.log in production code",
                    line=i + 1,
                    severity="warning",
                    fix="Remove or use proper logging"
                ))
            
            # Missing return type on exported functions
            if line.strip().startswith('export function') and ') {' in line and ': ' not in line.split(')')[0]:
                violations.append(StyleViolation(
                    rule="explicit-return-type",
                    message="Exported function missing return type",
                    line=i + 1,
                    severity="info",
                    fix="Add return type annotation"
                ))
        
        return violations
    
    def _check_colors(self, lines: List[str]) -> List[StyleViolation]:
        """Check for hardcoded colors"""
        violations = []
        allowed_colors = set(self.style["colors"].values())
        allowed_colors.update(['#0d1117', '#161b22', '#FFD43B', '#58a6ff', '#3fb950', '#f85149', '#d29922', '#a371f7'])
        
        color_pattern = re.compile(r'#[0-9a-fA-F]{6}')
        
        for i, line in enumerate(lines):
            matches = color_pattern.findall(line)
            for color in matches:
                if color not in allowed_colors:
                    # Find closest allowed color
                    closest = self._closest_color(color)
                    violations.append(StyleViolation(
                        rule="hardcoded-color",
                        message=f"Hardcoded color {color} - use style token",
                        line=i + 1,
                        severity="error",
                        fix=f"Replace with {closest} or var(--color-name)"
                    ))
        
        return violations
    
    def _closest_color(self, color: str) -> str:
        """Find closest allowed color token"""
        # Simple mapping for common cases
        color_lower = color.lower()
        mappings = {
            '#ffffff': 'var(--text)',
            '#000000': 'var(--bg)',
            '#ffd700': 'var(--accent)',
            '#00ff00': 'var(--success)',
            '#ff0000': 'var(--error)',
            '#0000ff': 'var(--info)',
        }
        return mappings.get(color_lower, 'var(--accent)')
    
    def _check_fonts(self, lines: List[str]) -> List[StyleViolation]:
        """Check font usage"""
        violations = []
        for i, line in enumerate(lines):
            if 'font-family' in line or 'fontFamily' in line:
                if 'JetBrains Mono' not in line and 'var(--font' not in line and 'monospace' not in line:
                    violations.append(StyleViolation(
                        rule="font-family",
                        message="Font not using JetBrains Mono or style token",
                        line=i + 1,
                        severity="error",
                        fix="Use var(--font-mono) or 'JetBrains Mono'"
                    ))
            
            # Font weight numbers instead of names
            if 'font-weight' in line or 'fontWeight' in line:
                if re.search(r'font-?weight\s*[=:]\s*[4-7]00', line):
                    violations.append(StyleViolation(
                        rule="font-weight-numeric",
                        message="Numeric font weight - use named weights",
                        line=i + 1,
                        severity="info",
                        fix="Use 'normal', 'medium', 'bold' or style tokens"
                    ))
        
        return violations
    
    def _check_animation(self, lines: List[str]) -> List[StyleViolation]:
        """Check animation easing and duration"""
        violations = []
        for i, line in enumerate(lines):
            # Check for non-standard easing
            easing_patterns = [
                (r'ease-(in|out|in-out)(?!-expo)', 'Use easeOutExpo'),
                (r'linear', 'Use easeOutExpo for entrance'),
                (r'cubic-bezier\((?!0\.19, 1, 0\.22, 1)', 'Use standard easeOutExpo bezier'),
            ]
            
            for pattern, fix in easing_patterns:
                if re.search(pattern, line):
                    violations.append(StyleViolation(
                        rule="non-standard-easing",
                        message=f"Non-standard easing detected",
                        line=i + 1,
                        severity="warning",
                        fix=fix
                    ))
            
            # Check for missing animation on visible changes
            if any(prop in line for prop in ['opacity', 'transform', 'translate', 'scale', 'rotate']):
                if 'transition' not in line and 'animate' not in line and 'transition' not in '\n'.join(lines[max(0,i-5):i]):
                    violations.append(StyleViolation(
                        rule="missing-transition",
                        message="Visual change without transition/animation",
                        line=i + 1,
                        severity="warning",
                        fix="Add transition or animate prop"
                    ))
        
        return violations
    
    def _check_spacing(self, lines: List[str]) -> List[StyleViolation]:
        """Check spacing uses design tokens"""
        violations = []
        for i, line in enumerate(lines):
            # Hardcoded pixel values for spacing
            px_matches = re.findall(r'(\d+)px', line)
            for px in px_matches:
                val = int(px)
                if val not in [0, 4, 8, 12, 16, 20, 24, 32, 40, 48, 64, 80, 96, 128]:
                    violations.append(StyleViolation(
                        rule="non-standard-spacing",
                        message=f"Non-standard spacing: {px}px",
                        line=i + 1,
                        severity="info",
                        fix=f"Use nearest spacing token (base 8px scale)"
                    ))
        
        return violations
    
    def _check_safe_zones(self, lines: List[str]) -> List[StyleViolation]:
        """Check safe zone compliance"""
        violations = []
        for i, line in enumerate(lines):
            # Full width/height without calc for safe zones
            if 'width: 100%' in line or 'width="100%"' in line:
                if 'calc(' not in line and 'var(--safe' not in line:
                    violations.append(StyleViolation(
                        rule="safe-zone-width",
                        message="Full width without safe zone margins",
                        line=i + 1,
                        severity="warning",
                        fix="Use calc(100% - 20%) or safe zone aware container"
                    ))
            
            if 'height: 100%' in line or 'height="100%"' in line:
                if 'calc(' not in line and 'var(--safe' not in line:
                    violations.append(StyleViolation(
                        rule="safe-zone-height",
                        message="Full height without safe zone margins",
                        line=i + 1,
                        severity="warning",
                        fix="Use calc(100% - 30%) for caption space"
                    ))
        
        return violations
    
    def _check_imports(self, lines: List[str]) -> List[StyleViolation]:
        """Check import patterns"""
        violations = []
        for i, line in enumerate(lines):
            # Relative imports that should be absolute
            if "from '../../" in line or "from '../../../" in line:
                violations.append(StyleViolation(
                    rule="deep-relative-import",
                    message="Deep relative import - use path aliases",
                    line=i + 1,
                    severity="info",
                    fix="Use @/components/... or @/lib/..."
                ))
            
            # Missing React import when using JSX
            if ('<' in line and '>' in line and '/' not in line.split('<')[1][:10]) and \
               not any('import React' in l for l in lines[:i+1]):
                # Check if this is a component file
                if any('export' in l and ('function' in l or 'const' in l) for l in lines):
                    violations.append(StyleViolation(
                        rule="missing-react-import",
                        message="JSX used but React not imported",
                        line=i + 1,
                        severity="error",
                        fix="Add 'import React from \"react\"'"
                    ))
        
        return violations
    
    def auto_fix(self, code: str) -> str:
        """Automatically fix common style violations"""
        lines = code.split('\n')
        fixed_lines = []
        
        for line in lines:
            fixed_line = line
            
            # Fix hardcoded colors
            fixed_line = self._fix_colors(fixed_line)
            
            # Fix font family
            fixed_line = self._fix_fonts(fixed_line)
            
            # Fix easing
            fixed_line = self._fix_easing(fixed_line)
            
            # Fix spacing
            fixed_line = self._fix_spacing(fixed_line)
            
            # Fix safe zones
            fixed_line = self._fix_safe_zones(fixed_line)
            
            fixed_lines.append(fixed_line)
        
        return '\n'.join(fixed_lines)
    
    def _fix_colors(self, line: str) -> str:
        """Replace hardcoded colors with nearest palette token"""
        color_map = {
            '#0d1117': 'var(--bg)',
            '#161b22': 'var(--card)',
            '#FFD43B': 'var(--accent)',
            '#d29922': 'var(--accent-hover)',
            '#58a6ff': 'var(--info)',
            '#3fb950': 'var(--success)',
            '#f85149': 'var(--error)',
            '#8b949e': 'var(--text-muted)',
            '#e6edf3': 'var(--text)',
            '#30363d': 'var(--border)',
        }
        
        for hex_color, token in color_map.items():
            line = line.replace(hex_color, token)
            line = line.replace(hex_color.lower(), token)
        
        # Map any remaining hex colors to the nearest palette token
        palette = [
            ('var(--bg)', (13, 17, 23)),
            ('var(--card)', (22, 27, 34)),
            ('var(--accent)', (255, 212, 59)),
            ('var(--accent-hover)', (210, 153, 34)),
            ('var(--info)', (88, 166, 255)),
            ('var(--success)', (63, 185, 80)),
            ('var(--error)', (248, 81, 73)),
            ('var(--text)', (230, 237, 243)),
            ('var(--text-muted)', (139, 148, 158)),
            ('var(--border)', (48, 54, 61)),
        ]
        
        def nearest_token(match):
            hex_val = match.group(0)
            try:
                r = int(hex_val[1:3], 16)
                g = int(hex_val[3:5], 16)
                b = int(hex_val[5:7], 16)
            except ValueError:
                return hex_val
            best_token, best_dist = None, float('inf')
            for token, (pr, pg, pb) in palette:
                dist = (r - pr) ** 2 + (g - pg) ** 2 + (b - pb) ** 2
                if dist < best_dist:
                    best_dist = dist
                    best_token = token
            return best_token or hex_val
        
        import re as _re
        line = _re.sub(r'#[0-9a-fA-F]{6}\b', nearest_token, line)
        
        return line
    
    def _fix_fonts(self, line: str) -> str:
        """Fix font family references (targeted: only the fontFamily value)"""
        import re as _re
        if 'font-family' not in line and 'fontFamily' not in line:
            return line
        if 'JetBrains' in line or 'var(--font' in line:
            # Still normalize plain monospace/system-ui if present
            if 'monospace' in line and 'JetBrains' not in line and 'var(--font-mono' not in line:
                line = line.replace('monospace', "var(--font-mono, 'JetBrains Mono', monospace)")
            return line
        
        # fontFamily: "Arial" / fontFamily: 'Arial' / font-family: Arial
        line = _re.sub(
            r'(font-?[Ff]amily\s*[:=]\s*)(["\'])([^"\']+)\2',
            lambda m: f"{m.group(1)}{m.group(2)}var(--font-mono){m.group(2)}"
                      if 'var(--font' not in m.group(3) and 'JetBrains' not in m.group(3)
                      else m.group(0),
            line
        )
        # fontFamily: font  (bare identifier value)
        line = _re.sub(
            r'(font-?[Ff]amily\s*[:=]\s*)(?!["\']|var\()([A-Za-z_][A-Za-z0-9_-]*)(?=\s*[,;}])',
            r'\1var(--font-mono)',
            line
        )
        return line
    
    def _fix_easing(self, line: str) -> str:
        """Fix easing functions without double-replacing easeOutExpo"""
        import re as _re
        if 'easeOutExpo' in line:
            return line
        # Order longest/most specific first, then single-word easings
        line = _re.sub(r'\bease-in-out\b', 'easeOutExpo', line)
        line = _re.sub(r'\bease-in\b', 'easeOutExpo', line)
        line = _re.sub(r'\bease-out\b', 'easeOutExpo', line)
        line = _re.sub(r'\blinear\b', 'easeOutExpo', line)
        return line
    
    def _fix_spacing(self, line: str) -> str:
        """Fix spacing to use 8px scale"""
        # Replace common pixel values with rem/tokens
        spacing_map = {
            '4px': 'var(--space-0.5)',
            '8px': 'var(--space-1)',
            '12px': 'var(--space-1.5)',
            '16px': 'var(--space-2)',
            '20px': 'var(--space-2.5)',
            '24px': 'var(--space-3)',
            '32px': 'var(--space-4)',
            '40px': 'var(--space-5)',
            '48px': 'var(--space-6)',
            '64px': 'var(--space-8)',
        }
        
        for px, token in spacing_map.items():
            line = line.replace(px, token)
        
        return line
    
    def _fix_safe_zones(self, line: str) -> str:
        """Fix safe zone issues"""
        if 'width: 100%' in line and 'calc(' not in line:
            line = line.replace('width: 100%', 'width: calc(100% - var(--safe-horizontal, 20%))')
        if 'height: 100%' in line and 'calc(' not in line:
            line = line.replace('height: 100%', 'height: calc(100% - var(--safe-vertical, 30%))')
        return line


def enforce_style(code: str, pipeline: str = "code_first") -> Tuple[str, List[StyleViolation]]:
    """Main entry point: check and auto-fix style"""
    enforcer = StyleEnforcer(pipeline)
    violations = enforcer.check(code)
    fixed_code = enforcer.auto_fix(code)
    return fixed_code, violations


# CSS Variables for injection into rendered output
LEMO_CSS_VARIABLES = """
:root {
  /* Colors */
  --bg: #0d1117;
  --bg-elevated: #161b22;
  --card: #161b22;
  --border: #30363d;
  --accent: #FFD43B;
  --accent-hover: #d29922;
  --text: #e6edf3;
  --text-muted: #8b949e;
  --success: #3fb950;
  --error: #f85149;
  --info: #58a6ff;
  --purple: #a371f7;
  
  /* Fonts */
  --font-mono: 'JetBrains Mono', monospace;
  --font-sans: system-ui, -apple-system, sans-serif;
  
  /* Spacing */
  --space-1: 8px;
  --space-2: 16px;
  --space-3: 24px;
  --space-4: 32px;
  --space-5: 48px;
  --space-6: 64px;
  --space-8: 128px;
  
  /* Border Radius */
  --radius-sm: 4px;
  --radius-md: 8px;
  --radius-lg: 12px;
  --radius-full: 9999px;
  
  /* Animation */
  --ease-out-expo: cubic-bezier(0.19, 1, 0.22, 1);
  --ease-spring: cubic-bezier(0.34, 1.56, 0.64, 1);
  --duration-fast: 150ms;
  --duration-normal: 300ms;
  --duration-slow: 500ms;
  
  /* Safe Zones */
  --safe-horizontal: 20%;
  --safe-vertical: 30%;
}
"""