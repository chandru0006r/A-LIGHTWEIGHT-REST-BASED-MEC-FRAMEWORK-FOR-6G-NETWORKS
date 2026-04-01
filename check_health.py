import requests
import json
import os

# Standardized ports for all experimental depths
endpoints = {
    "d=1 (Native)": "http://localhost:8000/invoke",
    "d=2 (Docker)": "http://localhost:8001/invoke",
    "d=3 (K3s)   ": "http://localhost:8002/invoke",
    "d=4 (K8s)   ": "http://localhost:8003/invoke"
}

def check_health():
    print("============================================================")
    print("  MEC FRAMEWORK: STANDARDIZED HEALTH CHECK")
    print("============================================================")
    
    all_ok = True
    for name, url in endpoints.items():
        try:
            # Unified POST /invoke
            response = requests.post(url, json={"args": []}, timeout=2)
            
            if response.status_code == 200:
                print(f"  {name:<15} : ✅ ONLINE")
            else:
                print(f"  {name:<15} : ❌ ERROR (HTTP {response.status_code})")
                all_ok = False
        except requests.exceptions.ConnectionError:
            print(f"  {name:<15} : ❌ OFFLINE")
            all_ok = False
        except Exception as e:
            print(f"  {name:<15} : ❌ FAILED ({type(e).__name__})")
            all_ok = False
    
    print("============================================================")
    if all_ok:
        print("  SUCCESS: All components are URLLC-ready.")
    else:
        print("  WARNING: Some components are offline.")
    print("============================================================")

if __name__ == "__main__":
    check_health()
