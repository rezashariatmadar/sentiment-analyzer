# 🔧 Fix RabbitMQ Cookie Authentication Issue

You're getting a cookie mismatch error. This is common on Windows and easy to fix.

## 🚨 **The Problem**

RabbitMQ server and CLI tools use different Erlang cookies for authentication. The error shows:

- **Server cookie** vs **CLI cookie** mismatch
- **Node**: `rabbit@LAPTOP-6NEGD545`
- **CLI cookie hash**: `kZUAaGGKqPCw8ZIUh7gEPg==`

## ✅ **Solution: Run as Administrator**

### **Step 1: Open PowerShell as Administrator**

1. **Right-click** on PowerShell icon
2. **Select** "Run as Administrator"
3. **Navigate** to your project: `cd "C:\Users\Asus\Desktop\projects\sentiment"`

### **Step 2: Fix RabbitMQ Service (Administrator PowerShell)**

```powershell
# Stop RabbitMQ service
net stop RabbitMQ

# Remove any existing cookie files
Remove-Item "$env:USERPROFILE\.erlang.cookie" -ErrorAction SilentlyContinue
Remove-Item "$env:HOMEDRIVE$env:HOMEPATH\.erlang.cookie" -ErrorAction SilentlyContinue

# Start RabbitMQ service
net start RabbitMQ

# Wait a moment for service to fully start
Start-Sleep -Seconds 5

# Test RabbitMQ status
cd "C:\Program Files\RabbitMQ Server\rabbitmq_server-4.1.4\sbin"
.\rabbitmqctl.bat status
```

## 🔧 **Alternative Fix: Reset RabbitMQ**

If the above doesn't work, try a complete reset:

```powershell
# Stop RabbitMQ
net stop RabbitMQ

# Reset RabbitMQ node
cd "C:\Program Files\RabbitMQ Server\rabbitmq_server-4.1.4\sbin"
.\rabbitmqctl.bat stop_app
.\rabbitmqctl.bat reset
.\rabbitmqctl.bat start_app

# Restart service
net start RabbitMQ

# Test status
.\rabbitmqctl.bat status
```

## 🐰 **Enable Management Plugin**

Once RabbitMQ is working:

```powershell
# Enable management plugin
cd "C:\Program Files\RabbitMQ Server\rabbitmq_server-4.1.4\sbin"
.\rabbitmq-plugins.bat enable rabbitmq_management

# Restart service
net stop RabbitMQ
net start RabbitMQ
```

## ✅ **Verification Steps**

### **1. Check RabbitMQ Status:**

```powershell
cd "C:\Program Files\RabbitMQ Server\rabbitmq_server-4.1.4\sbin"
.\rabbitmqctl.bat status
```

**Expected output:**

```
Status of node rabbit@LAPTOP-6NEGD545 ...
Runtime

OS PID: XXXX
OS: Windows
Uptime (seconds): XX
RabbitMQ version: 4.1.4
...
```

### **2. Access Management Interface:**

- **Open browser**: <http://localhost:15672>
- **Login**: username=`guest`, password=`guest`
- **Should see**: RabbitMQ Management dashboard

### **3. Test with Django:**

```powershell
# Navigate back to your project
cd "C:\Users\Asus\Desktop\projects\sentiment"

# Update .env for production mode
# Change: CELERY_BROKER_URL=memory://
# To: CELERY_BROKER_URL=amqp://guest:guest@localhost:5672//
# Change: CELERY_EAGER=True
# To: CELERY_EAGER=False
```

## 🚀 **Start Celery Workers**

Once RabbitMQ is working:

### **Terminal 1 - Celery Worker:**

```powershell
cd "C:\Users\Asus\Desktop\projects\sentiment"
celery -A sentiment_analyzer worker --loglevel=info
```

### **Terminal 2 - Flower Monitoring (Optional):**

```powershell
cd "C:\Users\Asus\Desktop\projects\sentiment"
celery -A sentiment_analyzer flower --port=5555
```

### **Terminal 3 - Django Server:**

```powershell
cd "C:\Users\Asus\Desktop\projects\sentiment"
python manage.py runserver
```

## 🎯 **Success Indicators**

✅ **`rabbitmqctl status`** shows running node
✅ **Management UI** accessible at <http://localhost:15672>
✅ **Celery worker** connects without errors
✅ **Flower monitoring** shows active workers at <http://localhost:5555>
✅ **Django async features** work with real async processing

## 🚨 **If Still Having Issues**

### **Complete RabbitMQ Reinstall:**

```powershell
# Uninstall
choco uninstall rabbitmq -y

# Clean up
Remove-Item -Recurse -Force "C:\Program Files\RabbitMQ Server" -ErrorAction SilentlyContinue
Remove-Item "$env:USERPROFILE\.erlang.cookie" -ErrorAction SilentlyContinue

# Reinstall
choco install rabbitmq -y

# Enable management
cd "C:\Program Files\RabbitMQ Server\rabbitmq_server-*\sbin"
.\rabbitmq-plugins.bat enable rabbitmq_management

# Start service
net start RabbitMQ
```

## 📝 **Quick Commands Summary**

**Run these in Administrator PowerShell:**

```powershell
# Fix RabbitMQ
net stop RabbitMQ
net start RabbitMQ
cd "C:\Program Files\RabbitMQ Server\rabbitmq_server-4.1.4\sbin"
.\rabbitmqctl.bat status

# Enable management
.\rabbitmq-plugins.bat enable rabbitmq_management
net restart RabbitMQ

# Test management UI
Start-Process "http://localhost:15672"
```

The cookie issue should be resolved after restarting the RabbitMQ service as Administrator!
