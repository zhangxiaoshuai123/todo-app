# 待办事项（Todo）K8s 完整项目 Demo

一个用于学习 Kubernetes 的最小「前端 + 后端 + 数据库」三层微服务项目。

| 层 | 技术 | K8s 对象 |
|----|------|---------|
| 前端 | 静态页 + Nginx | Deployment + Service |
| 后端 | Python + Flask（REST API） | Deployment + Service |
| 数据库 | MySQL 8.0 | StatefulSet + Headless Service + PVC |
| 配置 | — | ConfigMap + Secret |
| 入口 | — | Ingress |

架构拓扑：

```
用户 → Ingress(/ 前端, /api 后端)
        ├─ /    → 前端 Service → 前端 Pod (Deployment)
        └─ /api → 后端 Service → 后端 Pod (Deployment) → MySQL Service(Headless) → MySQL Pod (StatefulSet) → PVC → 存储
```

---

## 一、项目结构

```
todo-app/
├── backend/
│   ├── app.py              # Flask 后端，读写 MySQL
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── index.html          # 静态页面
│   ├── app.js              # 前端逻辑，调用 /api/todos
│   ├── nginx.conf
│   └── Dockerfile
├── k8s/
│   ├── 00-namespace.yaml
│   ├── 01-secret.yaml      # 数据库密码（敏感）
│   ├── 02-configmap.yaml   # 后端连接配置（非敏感）
│   ├── 03-mysql.yaml       # StatefulSet + Headless Service + PVC
│   ├── 04-backend.yaml     # Deployment + Service
│   ├── 05-frontend.yaml    # Deployment + Service
│   └── 06-ingress.yaml
└── README.md
```

---

## 二、启动步骤（Docker Desktop，Windows）

### 第 1 步：确认集群可用

```powershell
kubectl version
kubectl get nodes          # 看到 docker-desktop 状态 Ready
```

### 第 2 步：构建镜像

> 使用 Docker Desktop 内置 K8s 时，本机构建的镜像可直接被集群拉取（配了 `imagePullPolicy: IfNotPresent`）。

```powershell
docker build -t backend:latest  ./backend
docker build -t frontend:latest ./frontend
```

### 第 3 步：安装 Ingress Controller（只需一次）

Docker Desktop 默认没有 Ingress Controller，需要手动装 nginx ingress：

```powershell
kubectl apply -f https://raw.githubusercontent.com/kubernetes/ingress-nginx/controller-v1.10.1/deploy/static/provider/cloud/deploy.yaml
```

### 第 4 步：部署应用

```powershell
kubectl apply -f k8s/
```

### 第 5 步：等待就绪

```powershell
kubectl -n todo-app get pods -w     # 等所有 Pod 变成 Running
```

> MySQL 首次启动要初始化，可能需要 30~60 秒；后端在 MySQL 就绪前，`/api` 会暂时返回 500，等 MySQL Ready 后自动恢复。

### 第 6 步：配置本地域名并访问

在 `C:\Windows\System32\drivers\etc\hosts` 文件末尾加一行：

```
127.0.0.1 todo.local
```

然后浏览器打开：**http://todo.local**

看到「待办事项」页面，能添加、能显示列表，即代表整条链路（前端 → 后端 → 数据库）全部打通。

---

## 三、验证「有状态 + 数据不丢」的核心特性

```powershell
# 1) 添加几条待办，记住内容
# 2) 删除数据库 Pod，观察 StatefulSet 自动重建
kubectl -n todo-app delete pod mysql-0
kubectl -n todo-app get pods -w        # mysql-0 会被自动重建
# 3) 刷新页面，之前的数据仍在 —— 证明持久化生效
```

---

## 四、常用排查命令

```powershell
kubectl -n todo-app get all                      # 查看所有资源
kubectl -n todo-app describe pod <pod名>          # 看详情与事件
kubectl -n todo-app logs <pod名>                  # 看日志
kubectl -n todo-app get events --sort-by=.metadata.creationTimestamp
```

---

## 五、不想装 Ingress？用 port-forward 临时调试

```powershell
# 单独转发后端（端口 5000 映射到 Service 的 80）
kubectl -n todo-app port-forward svc/backend 5000:80

# 另开一个终端测试后端 API
curl http://localhost:5000/api/todos
```

> 注意：`port-forward` 只通了后端这一条路，前端页面无法通过它调通 `/api`。完整联调仍建议用 Ingress。

---

## 六、清理

```powershell
kubectl delete -f k8s/
```

> 若想连数据一起删干净：`kubectl -n todo-app delete pvc data-mysql-0`。

---

## 七、下一步（进阶，对应大纲阶段 9）

- 用 **Helm** 把这一堆 YAML 打包成一个 Chart
- 用 **HPA** 给后端配自动扩缩容
- 给 Ingress 加 **TLS**（HTTPS）
- 接入 **Prometheus + Grafana** 监控
- 用 **GitOps（ArgoCD）** 管理部署
