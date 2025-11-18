@echo off
chcp 65001 >nul
echo ==========================================
echo 重置 PostgreSQL 密码
echo ==========================================
echo.
echo 此脚本将帮助你重置 postgres 用户的密码
echo.
echo 步骤：
echo 1. 找到 PostgreSQL 数据目录下的 pg_hba.conf 文件
echo    通常在: C:\Program Files\PostgreSQL\16\data\pg_hba.conf
echo.
echo 2. 用记事本打开 pg_hba.conf（需要管理员权限）
echo.
echo 3. 找到这一行：
echo    host    all             all             127.0.0.1/32            scram-sha-256
echo.
echo 4. 将 scram-sha-256 改为 trust：
echo    host    all             all             127.0.0.1/32            trust
echo.
echo 5. 保存文件并重启 PostgreSQL 服务：
echo    - 打开"服务"（services.msc）
echo    - 找到 postgresql-x64-16（或对应版本）
echo    - 右键 -> 重新启动
echo.
echo 6. 现在可以无密码连接，运行以下命令修改密码：
echo    psql -U postgres
echo    ALTER USER postgres WITH PASSWORD '新密码';
echo    \q
echo.
echo 7. 将 pg_hba.conf 中的 trust 改回 scram-sha-256
echo.
echo 8. 再次重启 PostgreSQL 服务
echo.
pause
