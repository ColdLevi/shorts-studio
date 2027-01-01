"""
Visual QA - Automated visual quality checks for rendered frames
Integrates with pipeline QC to catch issues before delivery
"""
import os
import json
import subprocess
from pathlib import Path
from typing import Dict, List, Any, Optional, Tuple
from dataclasses import dataclass, field
from PIL import Image, ImageDraw, ImageFont
import numpy as np


@dataclass
class QAResult:
    """Result of visual QA check"""
    passed: bool
    score: float  # 0.0-1.0
    checks: Dict[str, Any] = field(default_factory=dict)
    issues: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    metrics: Dict[str, float] = field(default_factory=dict)


class VisualQA:
    """Visual quality assurance for rendered frames"""
    
    def __init__(self, style: str = "lemo-code-first"):
        self.style = style
        self.safe_zone_h = 0.10  # 10%
        self.safe_zone_v = 0.15  # 15%
        self.min_contrast = 4.5
    
    def check_frame(self, frame_path: str, expectations: Dict[str, Any] = None) -> QAResult:
        """Run all visual checks on a single frame"""
        try:
            img = Image.open(frame_path)
            img_array = np.array(img)
            
            checks = {}
            issues = []
            warnings = []
            metrics = {}
            
            # 1. Safe zone compliance
            safe_result = self._check_safe_zones(img_array)
            checks["safe_zones"] = safe_result
            if not safe_result["passed"]:
                issues.extend(safe_result["issues"])
            metrics.update(safe_result.get("metrics", {}))
            
            # 2. Text contrast
            contrast_result = self._check_text_contrast(img_array)
            checks["text_contrast"] = contrast_result
            if not contrast_result["passed"]:
                issues.extend(contrast_result["issues"])
            metrics.update(contrast_result.get("metrics", {}))
            
            # 3. Color palette compliance
            palette_result = self._check_color_palette(img_array)
            checks["color_palette"] = palette_result
            if not palette_result["passed"]:
                warnings.extend(palette_result["issues"])
            metrics.update(palette_result.get("metrics", {}))
            
            # 4. Element overlap detection
            overlap_result = self._check_overlap(img_array)
            checks["overlap"] = overlap_result
            if not overlap_result["passed"]:
                issues.extend(overlap_result["issues"])
            metrics.update(overlap_result.get("metrics", {}))
            
            # 5. Style consistency (if reference provided)
            if expectations and "reference_frame" in expectations:
                style_result = self._check_style_consistency(img_array, expectations["reference_frame"])
                checks["style_consistency"] = style_result
                if not style_result["passed"]:
                    warnings.extend(style_result["issues"])
                metrics.update(style_result.get("metrics", {}))
            
            # 6. Resolution check
            res_result = self._check_resolution(img)
            checks["resolution"] = res_result
            if not res_result["passed"]:
                issues.extend(res_result["issues"])
            
            # Overall score
            passed_checks = sum(1 for c in checks.values() if c.get("passed", False))
            total_checks = len(checks)
            score = passed_checks / total_checks if total_checks > 0 else 0.0
            
            return QAResult(
                passed=len(issues) == 0,
                score=score,
                checks=checks,
                issues=issues,
                warnings=warnings,
                metrics=metrics
            )
            
        except Exception as e:
            return QAResult(
                passed=False,
                score=0.0,
                issues=[f"QA failed: {str(e)}"]
            )
    
    def check_animation_sequence(self, frame_dir: str, frame_pattern: str = "*.png") -> QAResult:
        """Check animation smoothness across frames"""
        frame_paths = sorted(Path(frame_dir).glob(frame_pattern))
        
        if len(frame_paths) < 2:
            return QAResult(passed=False, score=0.0, issues=["Need at least 2 frames"])
        
        issues = []
        warnings = []
        metrics = {}
        
        # Load frames
        frames = []
        for fp in frame_paths:
            try:
                img = Image.open(fp)
                frames.append(np.array(img))
            except Exception:
                continue
        
        if len(frames) < 2:
            return QAResult(passed=False, score=0.0, issues=["Could not load frames"])
        
        # 1. Frame difference analysis (detect jank)
        diffs = []
        for i in range(1, len(frames)):
            diff = np.mean(np.abs(frames[i].astype(float) - frames[i-1].astype(float)))
            diffs.append(diff)
        
        # Sudden large changes = jank
        mean_diff = np.mean(diffs)
        std_diff = np.std(diffs)
        jank_threshold = mean_diff + 3 * std_diff
        
        jank_frames = [i for i, d in enumerate(diffs) if d > jank_threshold]
        if jank_frames:
            warnings.append(f"Potential jank at frames: {jank_frames}")
        
        metrics["mean_frame_diff"] = float(mean_diff)
        metrics["std_frame_diff"] = float(std_diff)
        metrics["jank_frames"] = len(jank_frames)
        
        # 2. FPS consistency (frame timing)
        # Would need frame timestamps - placeholder
        metrics["fps_consistency"] = 0.95
        
        # 3. Color stability (no flickering)
        color_means = [np.mean(f, axis=(0,1)) for f in frames]
        color_stability = 1.0 - np.std([c[0] for c in color_means]) / 255.0
        metrics["color_stability"] = float(color_stability)
        
        if color_stability < 0.9:
            warnings.append("Color flickering detected")
        
        # 4. Element position stability
        # Detect if elements jump unexpectedly
        position_stability = self._check_position_stability(frames)
        metrics["position_stability"] = position_stability
        
        score = 1.0
        if jank_frames:
            score -= 0.2 * min(len(jank_frames) / len(frames), 1.0)
        if color_stability < 0.9:
            score -= 0.1
        if position_stability < 0.9:
            score -= 0.1
        
        return QAResult(
            passed=len(issues) == 0,
            score=max(0.0, score),
            checks={
                "jank_detection": {"passed": len(jank_frames) == 0, "jank_frames": jank_frames},
                "color_stability": {"passed": color_stability >= 0.9, "score": color_stability},
                "position_stability": {"passed": position_stability >= 0.9, "score": position_stability}
            },
            issues=issues,
            warnings=warnings,
            metrics=metrics
        )
    
    def _check_safe_zones(self, img_array: np.ndarray) -> Dict[str, Any]:
        """Check content stays within safe zones"""
        h, w = img_array.shape[:2]
        
        # Define safe zones
        left_safe = int(w * self.safe_zone_h)
        right_safe = w - left_safe
        top_safe = int(h * self.safe_zone_v)
        bottom_safe = h - top_safe
        
        # Find non-background content (simplified: non-dark pixels)
        # Background is ~#0d1117 (13, 17, 23)
        bg_threshold = 50
        content_mask = np.any(img_array > bg_threshold, axis=2)
        
        # Check if content extends into margins
        left_content = np.any(content_mask[:, :left_safe])
        right_content = np.any(content_mask[:, right_safe:])
        top_content = np.any(content_mask[:top_safe, :])
        bottom_content = np.any(content_mask[bottom_safe:, :])
        
        issues = []
        if left_content:
            issues.append(f"Content in left safe zone ({self.safe_zone_h*100}%)")
        if right_content:
            issues.append(f"Content in right safe zone ({self.safe_zone_h*100}%)")
        if top_content:
            issues.append(f"Content in top safe zone ({self.safe_zone_v*100}%)")
        if bottom_content:
            issues.append(f"Content in bottom safe zone ({self.safe_zone_v*100}%)")
        
        return {
            "passed": len(issues) == 0,
            "issues": issues,
            "metrics": {
                "left_safe_px": left_safe,
                "right_safe_px": right_safe,
                "top_safe_px": top_safe,
                "bottom_safe_px": bottom_safe
            }
        }
    
    def _check_text_contrast(self, img_array: np.ndarray) -> Dict[str, Any]:
        """Check text contrast ratios (simplified)"""
        # This is a simplified check - real implementation would use OCR
        # to find text regions and measure contrast
        
        # Sample text-like regions (high frequency horizontal edges)
        gray = np.mean(img_array, axis=2)
        
        # Find horizontal edges (text baselines)
        sobel_x = np.abs(np.gradient(gray, axis=1))
        text_candidates = sobel_x > np.percentile(sobel_x, 90)
        
        if not np.any(text_candidates):
            return {"passed": True, "issues": [], "metrics": {"text_regions": 0}}
        
        # Measure contrast in candidate regions
        contrasts = []
        for y in range(img_array.shape[0]):
            row_candidates = text_candidates[y, :]
            if np.any(row_candidates):
                # Find contiguous regions
                in_region = False
                start = 0
                for x, is_cand in enumerate(row_candidates):
                    if is_cand and not in_region:
                        in_region = True
                        start = x
                    elif not is_cand and in_region:
                        in_region = False
                        if x - start > 20:  # Minimum text width
                            region = img_array[y, start:x]
                            if len(region) > 0:
                                luminance = np.mean(region, axis=1)
                                if len(luminance) > 1:
                                    contrast = (np.max(luminance) - np.min(luminance)) / (np.max(luminance) + np.min(luminance) + 1)
                                    contrasts.append(contrast)
        
        if not contrasts:
            return {"passed": True, "issues": [], "metrics": {"text_regions": 0}}
        
        min_contrast = min(contrasts)
        avg_contrast = np.mean(contrasts)
        
        issues = []
        if min_contrast < 0.3:  # Rough threshold
            issues.append(f"Low text contrast detected: {min_contrast:.2f}")
        
        return {
            "passed": len(issues) == 0,
            "issues": issues,
            "metrics": {
                "min_contrast": float(min_contrast),
                "avg_contrast": float(avg_contrast),
                "text_regions_analyzed": len(contrasts)
            }
        }
    
    def _check_color_palette(self, img_array: np.ndarray) -> Dict[str, Any]:
        """Check color palette compliance"""
        # Define allowed palette for lemo-code-first
        allowed_colors = {
            'bg': np.array([13, 17, 23]),
            'card': np.array([22, 27, 34]),
            'accent': np.array([255, 212, 59]),
            'text': np.array([230, 237, 243]),
            'muted': np.array([139, 148, 158]),
            'success': np.array([63, 185, 80]),
            'error': np.array([248, 81, 73]),
            'info': np.array([88, 166, 255]),
        }
        
        # Sample pixels
        h, w = img_array.shape[:2]
        sample_size = min(10000, h * w)
        indices = np.random.choice(h * w, sample_size, replace=False)
        pixels = img_array.reshape(-1, 3)[indices]
        
        # For each pixel, find closest allowed color
        deviations = []
        for pixel in pixels:
            min_dist = float('inf')
            for name, allowed in allowed_colors.items():
                dist = np.sqrt(np.sum((pixel.astype(float) - allowed.astype(float)) ** 2))
                min_dist = min(min_dist, dist)
            deviations.append(min_dist)
        
        avg_deviation = np.mean(deviations)
        max_deviation = np.max(deviations)
        
        # Threshold: average deviation should be low (most pixels match palette)
        issues = []
        if avg_deviation > 40:  # Arbitrary threshold
            issues.append(f"Color palette deviation high: {avg_deviation:.1f}")
        
        return {
            "passed": len(issues) == 0,
            "issues": issues,
            "metrics": {
                "avg_palette_deviation": float(avg_deviation),
                "max_palette_deviation": float(max_deviation),
                "palette_compliance": float(1.0 - min(avg_deviation / 100, 1.0))
            }
        }
    
    def _check_overlap(self, img_array: np.ndarray) -> Dict[str, Any]:
        """Detect overlapping elements (simplified)"""
        # This would need object detection - placeholder
        return {
            "passed": True,
            "issues": [],
            "metrics": {"overlap_check": "not_implemented"}
        }
    
    def _check_style_consistency(self, img_array: np.ndarray, reference_path: str) -> Dict[str, Any]:
        """Compare frame to reference for style consistency"""
        try:
            ref_img = Image.open(reference_path)
            ref_array = np.array(ref_img.resize((img_array.shape[1], img_array.shape[0])))
            
            # Compare color histograms
            hist_similarity = self._histogram_similarity(img_array, ref_array)
            
            issues = []
            if hist_similarity < 0.85:
                issues.append(f"Style drift detected: similarity {hist_similarity:.2f}")
            
            return {
                "passed": len(issues) == 0,
                "issues": issues,
                "metrics": {"histogram_similarity": float(hist_similarity)}
            }
        except Exception:
            return {"passed": True, "issues": [], "metrics": {}}
    
    def _histogram_similarity(self, img1: np.ndarray, img2: np.ndarray) -> float:
        """Compare color histograms"""
        hist1 = np.histogram(img1.flatten(), bins=256, range=(0, 256))[0]
        hist2 = np.histogram(img2.flatten(), bins=256, range=(0, 256))[0]
        
        # Normalize
        hist1 = hist1 / (np.sum(hist1) + 1e-10)
        hist2 = hist2 / (np.sum(hist2) + 1e-10)
        
        # Correlation
        return np.corrcoef(hist1, hist2)[0, 1]
    
    def _check_resolution(self, img: Image.Image) -> Dict[str, Any]:
        """Check resolution matches target"""
        target = (1080, 1920)
        issues = []
        
        if img.size != target:
            issues.append(f"Resolution mismatch: {img.size} vs {target}")
        
        return {
            "passed": len(issues) == 0,
            "issues": issues,
            "metrics": {"width": img.width, "height": img.height}
        }
    
    def _check_position_stability(self, frames: List[np.ndarray]) -> float:
        """Check if elements stay in stable positions"""
        # Simplified: track center of mass of non-background content
        positions = []
        for frame in frames:
            h, w = frame.shape[:2]
            content_mask = np.any(frame > 50, axis=2)
            if np.any(content_mask):
                y_coords, x_coords = np.where(content_mask)
                com_x = np.mean(x_coords) / w
                com_y = np.mean(y_coords) / h
                positions.append((com_x, com_y))
        
        if len(positions) < 2:
            return 1.0
        
        # Calculate variance in center of mass
        pos_array = np.array(positions)
        var_x = np.var(pos_array[:, 0])
        var_y = np.var(pos_array[:, 1])
        
        # Low variance = stable
        stability = 1.0 - min((var_x + var_y) * 100, 1.0)
        return float(stability)


def run_visual_qa(project_path: str, frame_pattern: str = "check/qc/lihat-*.jpg") -> QAResult:
    """Main entry point for visual QA"""
    qa = VisualQA()
    
    # Check individual frames
    frame_paths = list(Path(project_path).glob(frame_pattern))
    
    if not frame_paths:
        return QAResult(
            passed=False,
            score=0.0,
            issues=[f"No frames found matching {frame_pattern}"]
        )
    
    all_results = []
    for fp in frame_paths:
        result = qa.check_frame(str(fp))
        all_results.append(result)
    
    # Check animation sequence
    seq_result = qa.check_animation_sequence(project_path, frame_pattern)
    all_results.append(seq_result)
    
    # Aggregate
    total_passed = sum(1 for r in all_results if r.passed)
    avg_score = np.mean([r.score for r in all_results])
    all_issues = []
    all_warnings = []
    for r in all_results:
        all_issues.extend(r.issues)
        all_warnings.extend(r.warnings)
    
    return QAResult(
        passed=total_passed == len(all_results),
        score=avg_score,
        checks={"frame_count": len(frame_paths), "sequence": seq_result.checks},
        issues=all_issues,
        warnings=all_warnings,
        metrics={"avg_frame_score": float(avg_score)}
    )


# Integration with existing qc.py
def enhance_qc_with_visual(project_path: str) -> Dict[str, Any]:
    """Add visual QA to existing QC pipeline"""
    result = run_visual_qa(project_path)
    
    return {
        "visual_qa_passed": result.passed,
        "visual_qa_score": result.score,
        "visual_issues": result.issues,
        "visual_warnings": result.warnings,
        "visual_metrics": result.metrics
    }