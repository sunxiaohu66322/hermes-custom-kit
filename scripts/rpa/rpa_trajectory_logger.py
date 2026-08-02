#!/usr/bin/env python3
"""RPA trajectory logger - call from any RPA script to record execution traces."""
import json, datetime, os, sys

TRAJ_DIR = os.path.expanduser("~/skillopt-workspace/rpa-trajectories")

def log_trajectory(script_name, params, result, error=None, duration=0, shop_id="unknown"):
    """Log an RPA execution trajectory for SkillOpt-Sleep to harvest.
    
    Args:
        script_name: Name of the RPA script (e.g. "collect_violations")
        params: Dict of parameters used
        result: "success" or "failure"
        error: Error message if failed
        duration: Execution time in seconds
        shop_id: Shop identifier if applicable
    """
    os.makedirs(TRAJ_DIR, exist_ok=True)
    traj = {
        "timestamp": datetime.datetime.now().isoformat(),
        "script": script_name,
        "params": params,
        "result": result,
        "error": error,
        "duration_sec": duration,
        "shop_id": shop_id,
    }
    logfile = f"{TRAJ_DIR}/{script_name}_{datetime.datetime.now().strftime('%Y%m%d')}.jsonl"
    with open(logfile, "a") as f:
        f.write(json.dumps(traj, ensure_ascii=False) + "\n")
    return traj

if __name__ == "__main__":
    # CLI: python3 rpa_trajectory_logger.py <script> <result> [shop_id] [error]
    script = sys.argv[1] if len(sys.argv) > 1 else "unknown"
    result = sys.argv[2] if len(sys.argv) > 2 else "success"
    shop_id = sys.argv[3] if len(sys.argv) > 3 else "unknown"
    error = sys.argv[4] if len(sys.argv) > 4 else None
    log_trajectory(script, {}, result, error, 0, shop_id)
    print(f"Logged: {script} {result} {shop_id}")
