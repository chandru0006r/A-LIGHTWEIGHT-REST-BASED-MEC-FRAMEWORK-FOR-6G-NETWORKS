
# Prototype Implementation Logs

## Environment

- Host OS: Windows 10
- Virtualization: WSL2
- Kubernetes: Minikube
- Container Runtime: Docker
- Application Runtime: Python 3.13
- Service Port: 8000

---

## 1. Docker Image Verification

```bash
minikube ssh
docker images
```

Relevant image:

```
IMAGE                      ID              SIZE
k8s-baseline-mec:latest    a185b9c88dc5    145MB
```

---

## 2. Kubernetes Deployment

Delete previous deployment:

```bash
kubectl delete deployment mec-baseline
```

Apply deployment:

```bash
kubectl apply -f deployment.yaml
```

Verify pod:

```bash
kubectl get pods
```

```
NAME                             READY   STATUS    RESTARTS   AGE
mec-baseline-548855cf47-6brkn    1/1     Running   0          7s
```

---

## 3. Port Forwarding

```bash
kubectl port-forward pod/mec-baseline-548855cf47-6brkn 8000:8000
```

Output:

```
Forwarding from 127.0.0.1:8000 -> 8000
Forwarding from [::1]:8000 -> 8000
Handling connection for 8000
```

Service endpoint:

```
http://localhost:8000
```

---

## 4. Direct REST Invocation

```bash
curl -X POST http://localhost:8000/invoke
```

Sample response:

```json
{"stdout":"Python 3.13.12\n","execution_time":0.0014}
```

Observed execution time range:

```
0.0013 s – 0.0019 s
```

---

## 5. End-to-End Latency Measurement (Direct Path)

```powershell
Measure-Command { curl.exe -X POST http://localhost:8000/invoke }
```

Run 1:

```
Days              : 0
Hours             : 0
Minutes           : 0
Seconds           : 0
Milliseconds      : 54
Ticks             : 549644
TotalDays         : 6.36162037037037E-07
TotalHours        : 1.52678888888889E-05
TotalMinutes      : 0.000916073333333333
TotalSeconds      : 0.0549644
TotalMilliseconds : 54.9644
```

Run 2:

```
Days              : 0
Hours             : 0
Minutes           : 0
Seconds           : 0
Milliseconds      : 46
Ticks             : 462214
TotalDays         : 5.34969907407407E-07
TotalHours        : 1.28392777777778E-05
TotalMinutes      : 0.000770356666666667
TotalSeconds      : 0.0462214
TotalMilliseconds : 46.2214
```

Observed range:

```
46 ms – 55 ms
```

---

## 6. Orchestrated Service Path Latency

```powershell
Measure-Command { curl.exe -X POST http://localhost:8000/api/v1/services/identity-service/invoke }
```

```
Days              : 0
Hours             : 0
Minutes           : 0
Seconds           : 0
Milliseconds      : 62
Ticks             : 628153
TotalDays         : 7.27028935185185E-07
TotalHours        : 1.74486944444444E-05
TotalMinutes      : 0.00104692166666667
TotalSeconds      : 0.0628153
TotalMilliseconds : 62.8153
```

Observed latency:

```
~62 ms
```

---

## Summary

Lightweight Direct REST:
- 46–55 ms (end-to-end)
- ~1.4 ms (service execution only)

Orchestrated Path:
- ~62 ms end-to-end latency
