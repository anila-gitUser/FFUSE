from config.paths import get_test_results_dir, get_merged_results_path
#!/usr/bin/env python3
"""
Analysis Framework for HDF5 Fault Injection Testing

Analyzes test results and generates insights for research paper:
- Robustness metrics
- Data integrity assessment
- Error handling effectiveness
- Research findings and recommendations
"""

import json
import sys
from pathlib import Path
from typing import List, Dict, Tuple
from collections import defaultdict
import statistics

class TestResultAnalyzer:
    """Analyze test results and generate insights"""
    
    def __init__(self, results_file: str = "/home/anila/test_results/test_results.json"):
        self.results_file = Path(results_file)
        self.results: List[Dict] = []
        self.load_results()
    
    def load_results(self) -> bool:
        """Load test results from JSON file"""
        try:
            with open(self.results_file, 'r') as f:
                data = json.load(f)
            
            # Handle both formats:
            # 1. Old format: direct list of results
            # 2. New format: {"metadata": {...}, "test_results": [...]}
            if isinstance(data, list):
                self.results = data
            elif isinstance(data, dict) and "test_results" in data:
                self.results = data["test_results"]
            elif isinstance(data, dict):
                # Legacy format with different structure
                print("Warning: Unexpected JSON structure, attempting to extract results...")
                self.results = data.get("results", []) or list(data.values())
            else:
                print("Error: Unrecognized results format")
                return False
            
            print(f"Loaded {len(self.results)} test results")
            return True
        except FileNotFoundError:
            print(f"Results file not found: {self.results_file}")
            return False
        except json.JSONDecodeError:
            print(f"Invalid JSON in results file: {self.results_file}")
            return False
    
    def calculate_robustness_metrics(self) -> Dict:
        """Calculate application robustness metrics"""
        if not self.results:
            return {}
        
        total_tests = len(self.results)
        crashes = sum(1 for r in self.results if r["application_crashed"])
        silent_failures = sum(1 for r in self.results if r["silent_failure"])
        data_ok = sum(1 for r in self.results if r["data_integrity_ok"])
        error_reported = sum(1 for r in self.results if r["error_reported"])
        
        # FIORE Score: Failure-to-Info Ratio
        # Lower is better (fewer errors without info)
        failures_without_info = sum(
            1 for r in self.results 
            if r["application_crashed"] and not r["error_reported"]
        )
        fiore_score = failures_without_info / total_tests if total_tests > 0 else 0
        
        return {
            "total_tests": total_tests,
            "crashes": crashes,
            "crash_rate": f"{crashes/total_tests*100:.1f}%",
            "silent_failures": silent_failures,
            "silent_failure_rate": f"{silent_failures/total_tests*100:.1f}%",
            "data_integrity_ok": data_ok,
            "data_integrity_ok_rate": f"{data_ok/total_tests*100:.1f}%",
            "error_reported": error_reported,
            "error_detection_rate": f"{error_reported/total_tests*100:.1f}%",
            "fiore_score": f"{fiore_score:.2f}",
            "robustness_assessment": self._assess_robustness(crashes, silent_failures, total_tests)
        }
    
    def _assess_robustness(self, crashes: int, silent_failures: int, total: int) -> str:
        """Assess overall robustness"""
        failure_rate = (crashes + silent_failures) / total if total > 0 else 0
        
        if failure_rate < 0.05:
            return "EXCELLENT - Very robust, handles most faults gracefully"
        elif failure_rate < 0.15:
            return "GOOD - Handles most faults, some edge cases"
        elif failure_rate < 0.30:
            return "FAIR - Handles common faults but crashes on others"
        elif failure_rate < 0.50:
            return "POOR - Frequently crashes or fails silently"
        else:
            return "VERY POOR - Cannot reliably handle faults"
    
    def analyze_by_error_code(self) -> Dict:
        """Analyze behavior for each error code"""
        by_error = defaultdict(lambda: {
            "tests": 0,
            "crashes": 0,
            "silent_failures": 0,
            "data_ok": 0,
            "error_reported": 0,
            "operations": defaultdict(int)
        })
        
        for r in self.results:
            if "error_name" not in r.get("test_config", {}):
                continue
            
            error_name = r["test_config"]["error_name"]
            operation = r["test_config"].get("operation", "unknown")
            
            stats = by_error[error_name]
            stats["tests"] += 1
            if r["application_crashed"]:
                stats["crashes"] += 1
            if r["silent_failure"]:
                stats["silent_failures"] += 1
            if r["data_integrity_ok"]:
                stats["data_ok"] += 1
            if r["error_reported"]:
                stats["error_reported"] += 1
            stats["operations"][operation] += 1
        
        # Convert to serializable format
        result = {}
        for error_name, stats in by_error.items():
            result[error_name] = {
                "total_tests": stats["tests"],
                "crashes": stats["crashes"],
                "crash_rate": f"{stats['crashes']/stats['tests']*100:.1f}%" if stats["tests"] > 0 else "0%",
                "silent_failures": stats["silent_failures"],
                "silent_failure_rate": f"{stats['silent_failures']/stats['tests']*100:.1f}%" if stats["tests"] > 0 else "0%",
                "data_integrity_ok": stats["data_ok"],
                "error_reported": stats["error_reported"],
                "error_detection_rate": f"{stats['error_reported']/stats['tests']*100:.1f}%" if stats["tests"] > 0 else "0%",
                "operations_tested": dict(stats["operations"]),
                "assessment": self._assess_error_handling(
                    stats["crashes"], stats["silent_failures"], stats["tests"]
                )
            }
        
        return result
    
    def _assess_error_handling(self, crashes: int, silent: int, total: int) -> str:
        """Assess error-specific handling"""
        failure_rate = (crashes + silent) / total if total > 0 else 0
        crash_only = crashes / total if total > 0 else 0
        
        if failure_rate == 0:
            return "HANDLED - All attempts succeeded or retried"
        elif crash_only > 0.7:
            return "NOT HANDLED - Crashes immediately"
        elif silent > crashes:
            return "SILENTLY IGNORED - No error indication to user"
        else:
            return "PARTIALLY HANDLED - Some retries or recovery"
    
    def analyze_by_phase(self) -> Dict:
        """Analyze results grouped by test phase"""
        by_phase = defaultdict(lambda: {
            "tests": 0,
            "crashes": 0,
            "silent_failures": 0,
            "data_ok": 0
        })
        
        for r in self.results:
            phase = r.get("phase", "unknown")
            stats = by_phase[phase]
            stats["tests"] += 1
            if r["application_crashed"]:
                stats["crashes"] += 1
            if r["silent_failure"]:
                stats["silent_failures"] += 1
            if r["data_integrity_ok"]:
                stats["data_ok"] += 1
        
        result = {}
        for phase, stats in by_phase.items():
            total = stats["tests"]
            result[phase] = {
                "total_tests": total,
                "crashes": stats["crashes"],
                "crash_rate": f"{stats['crashes']/total*100:.1f}%" if total > 0 else "0%",
                "silent_failures": stats["silent_failures"],
                "silent_failure_rate": f"{stats['silent_failures']/total*100:.1f}%" if total > 0 else "0%",
                "data_integrity_ok": stats["data_ok"],
                "data_integrity_rate": f"{stats['data_ok']/total*100:.1f}%" if total > 0 else "0%"
            }
        
        return result
    
    def analyze_short_io(self) -> Dict:
        """Analyze short read/write handling"""
        short_io_results = []
        
        for r in self.results:
            if "short" not in r.get("test_id", ""):
                continue
            
            test_id = r["test_id"]
            operation = r["test_config"].get("operation", "unknown")
            short_by = r["test_config"].get("short_by_bytes", 0)
            
            short_io_results.append({
                "test_id": test_id,
                "operation": operation,
                "short_by_bytes": short_by,
                "application_crashed": r["application_crashed"],
                "retried": r["retried"],
                "data_integrity": "ok" if r["data_integrity_ok"] else "corrupted",
                "assessment": self._assess_short_io(r)
            })
        
        # Summarize
        total = len(short_io_results)
        retried = sum(1 for r in short_io_results if r["retried"])
        integrity_ok = sum(1 for r in short_io_results if r["data_integrity"] == "ok")
        
        return {
            "total_tests": total,
            "tests": short_io_results,
            "retry_rate": f"{retried/total*100:.1f}%" if total > 0 else "0%",
            "data_integrity_rate": f"{integrity_ok/total*100:.1f}%" if total > 0 else "0%",
            "assessment": self._assess_short_io_overall(total, retried, integrity_ok)
        }
    
    def _assess_short_io(self, result: Dict) -> str:
        """Assess individual short I/O handling"""
        if result["retried"]:
            if result["data_integrity_ok"]:
                return "HANDLED - Retried and completed successfully"
            else:
                return "PARTIALLY HANDLED - Retried but data lost"
        else:
            if result["data_integrity_ok"]:
                return "NOT RETRIED - Success without needed retry (unusual)"
            else:
                return "NOT HANDLED - No retry, data lost"
    
    def _assess_short_io_overall(self, total: int, retried: int, integrity_ok: int) -> str:
        """Assess overall short I/O handling"""
        if integrity_ok == total:
            return "EXCELLENT - All short I/O handled correctly"
        elif retried > 0:
            success_rate = integrity_ok / total if total > 0 else 0
            if success_rate > 0.7:
                return "GOOD - Retries work but have some failures"
            else:
                return "POOR - Retries fail too often"
        else:
            return "VERY POOR - No retry logic for short I/O"
    
    def generate_research_findings(self) -> Dict:
        """Generate key findings for research paper"""
        robustness = self.calculate_robustness_metrics()
        by_error = self.analyze_by_error_code()
        by_phase = self.analyze_by_phase()
        short_io = self.analyze_short_io()
        
        findings = {
            "research_questions": {
                "Q1_fault_handling": {
                    "question": "Can HDF5 application handle faults well?",
                    "metric": "Error detection rate",
                    "result": robustness.get("error_detection_rate", "0%"),
                    "assessment": robustness.get("robustness_assessment", "Unknown")
                },
                "Q2_wrong_results": {
                    "question": "Does application produce wrong results or ignore faults?",
                    "metrics": {
                        "silent_failure_rate": robustness.get("silent_failure_rate", "0%"),
                        "data_corruption_rate": f"{100 - float(robustness.get('data_integrity_ok_rate', '0%').rstrip('%')):.1f}%"
                    },
                    "assessment": "CONCERN - Silent failures detected" if float(robustness.get("silent_failure_rate", "0%").rstrip("%")) > 0 else "OK - No silent failures detected"
                },
                "Q3_robustness": {
                    "question": "How robust is the application?",
                    "fiore_score": robustness.get("fiore_score", "1.00"),
                    "crash_rate": robustness.get("crash_rate", "0%"),
                    "assessment": robustness.get("robustness_assessment", "Unknown")
                },
                "Q4_working_conditions": {
                    "question": "When does it work and when does it fail?",
                    "by_error_type": by_error,
                    "by_test_phase": by_phase
                },
                "Q5_short_io": {
                    "question": "How are short reads/writes handled?",
                    "retry_rate": short_io.get("retry_rate", "0%"),
                    "data_integrity_rate": short_io.get("data_integrity_rate", "0%"),
                    "assessment": short_io.get("assessment", "Unknown")
                }
            },
            "critical_weaknesses": self._identify_weaknesses(by_error, robustness),
            "strengths": self._identify_strengths(by_error, robustness),
            "recommendations": self._generate_recommendations(by_error, robustness, short_io)
        }
        
        return findings
    
    def _identify_weaknesses(self, by_error: Dict, robustness: Dict) -> List[str]:
        """Identify critical weaknesses"""
        weaknesses = []
        
        # High crash rate
        crash_rate = float(robustness.get("crash_rate", "0%").rstrip("%"))
        if crash_rate > 10:
            weaknesses.append(f"HIGH CRASH RATE ({crash_rate:.1f}%) - Application is fragile")
        
        # Silent failures
        silent_rate = float(robustness.get("silent_failure_rate", "0%").rstrip("%"))
        if silent_rate > 5:
            weaknesses.append(f"SILENT FAILURES ({silent_rate:.1f}%) - Data may be corrupted without warning")
        
        # Error-specific issues
        for error_name, stats in by_error.items():
            crash_rate = float(stats.get("crash_rate", "0%").rstrip("%"))
            if crash_rate > 50:
                weaknesses.append(f"{error_name}: High crash rate ({crash_rate:.1f}%) - Not handled well")
            
            silent_rate = float(stats.get("silent_failure_rate", "0%").rstrip("%"))
            if silent_rate > 20:
                weaknesses.append(f"{error_name}: Silent failures ({silent_rate:.1f}%) - Dangerous condition")
        
        return weaknesses
    
    def _identify_strengths(self, by_error: Dict, robustness: Dict) -> List[str]:
        """Identify application strengths"""
        strengths = []
        
        # Good error detection
        detection_rate = float(robustness.get("error_detection_rate", "0%").rstrip("%"))
        if detection_rate > 90:
            strengths.append(f"GOOD ERROR DETECTION ({detection_rate:.1f}%) - Errors are caught")
        
        # Low crash rate
        crash_rate = float(robustness.get("crash_rate", "0%").rstrip("%"))
        if crash_rate < 5:
            strengths.append(f"STABLE (< {crash_rate:.1f}% crash rate) - Application doesn't crash easily")
        
        # Good data integrity
        integrity_rate = float(robustness.get("data_integrity_ok_rate", "0%").rstrip("%"))
        if integrity_rate > 90:
            strengths.append(f"DATA INTEGRITY ({integrity_rate:.1f}%) - Data preservation is good")
        
        return strengths
    
    def _generate_recommendations(self, by_error: Dict, robustness: Dict, short_io: Dict) -> List[str]:
        """Generate recommendations for improvement"""
        recommendations = []
        
        # Improve error handling for problematic error codes
        for error_name, stats in by_error.items():
            crash_rate = float(stats.get("crash_rate", "0%").rstrip("%"))
            if crash_rate > 50:
                recommendations.append(f"Implement proper error handling for {error_name}")
        
        # Improve short I/O handling
        retry_rate = float(short_io.get("retry_rate", "0%").rstrip("%"))
        if retry_rate < 50:
            recommendations.append("Implement retry logic for short read/write operations")
        
        # Add data integrity checks
        silent_rate = float(robustness.get("silent_failure_rate", "0%").rstrip("%"))
        if silent_rate > 0:
            recommendations.append("Add integrity checks (checksums, signatures) to detect silent corruption")
        
        # Add comprehensive error reporting
        detection_rate = float(robustness.get("error_detection_rate", "0%").rstrip("%"))
        if detection_rate < 90:
            recommendations.append("Improve error reporting and diagnostics")
        
        return recommendations
    
    def save_report(self, output_file: str = "/home/anila/test_results/research_findings.json") -> bool:
        """Save analysis report"""
        try:
            findings = self.generate_research_findings()
            with open(output_file, 'w') as f:
                json.dump(findings, f, indent=2)
            print(f"Report saved to: {output_file}")
            return True
        except Exception as e:
            print(f"Error saving report: {e}")
            return False
    
    def print_summary(self) -> None:
        """Print summary to console"""
        findings = self.generate_research_findings()
        
        print("\n" + "="*80)
        print("HDF5 FAULT INJECTION TESTING - RESEARCH FINDINGS")
        print("="*80)
        
        print("\n[ROBUSTNESS METRICS]")
        robustness = findings["research_questions"]["Q3_robustness"]
        print(f"  FIORE Score: {robustness['fiore_score']}")
        print(f"  Crash Rate: {robustness['crash_rate']}")
        print(f"  Assessment: {robustness['assessment']}")
        
        print("\n[FAULT HANDLING]")
        q1 = findings["research_questions"]["Q1_fault_handling"]
        print(f"  Error Detection: {q1['result']}")
        print(f"  Assessment: {q1['assessment']}")
        
        print("\n[DATA INTEGRITY]")
        q2 = findings["research_questions"]["Q2_wrong_results"]
        print(f"  Silent Failure Rate: {q2['metrics']['silent_failure_rate']}")
        print(f"  Assessment: {q2['assessment']}")
        
        print("\n[SHORT I/O HANDLING]")
        q5 = findings["research_questions"]["Q5_short_io"]
        print(f"  Retry Rate: {q5['retry_rate']}")
        print(f"  Data Integrity: {q5['data_integrity_rate']}")
        print(f"  Assessment: {q5['assessment']}")
        
        print("\n[CRITICAL WEAKNESSES]")
        for weakness in findings["critical_weaknesses"]:
            print(f"  - {weakness}")
        
        print("\n[STRENGTHS]")
        for strength in findings["strengths"]:
            print(f"  + {strength}")
        
        print("\n[RECOMMENDATIONS]")
        for rec in findings["recommendations"]:
            print(f"  → {rec}")
        
        print("\n" + "="*80)

def main():
    """Main entry point"""
    if len(sys.argv) > 1:
        results_file = sys.argv[1]
    else:
        results_file = "/home/anila/test_results/test_results.json"
    
    analyzer = TestResultAnalyzer(results_file)
    analyzer.print_summary()
    analyzer.save_report()

if __name__ == "__main__":
    main()
