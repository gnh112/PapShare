-- PapperShare MySQL 初始化脚本（传统主机部署时手动执行）
-- 用法：mysql -uroot -p < deploy/init_mysql.sql
-- 注意：请先把下面的示例密码改成自己的强密码，并同步写入 backend/.env 的 DATABASE_URL

CREATE DATABASE IF NOT EXISTS pappershare
  DEFAULT CHARACTER SET utf8mb4
  DEFAULT COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'pappershare'@'localhost' IDENTIFIED BY 'pappershare123';
CREATE USER IF NOT EXISTS 'pappershare'@'%' IDENTIFIED BY 'pappershare123';

GRANT ALL PRIVILEGES ON pappershare.* TO 'pappershare'@'localhost';
GRANT ALL PRIVILEGES ON pappershare.* TO 'pappershare'@'%';

FLUSH PRIVILEGES;

-- 表结构由后端首次启动时 SQLAlchemy Base.metadata.create_all 自动创建。
-- 注册完账号后，如需设为管理员，可执行：
-- UPDATE pappershare.users SET role = 'admin' WHERE username = '你的账号';