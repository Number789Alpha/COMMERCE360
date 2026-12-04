-- Run as MySQL root to provision Commerce360 application & read-only AI users.
-- Replace passwords before running in production.

CREATE DATABASE IF NOT EXISTS commerce360 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;

CREATE USER IF NOT EXISTS 'commerce360_app'@'localhost' IDENTIFIED BY 'change_me';
CREATE USER IF NOT EXISTS 'commerce360_app'@'%' IDENTIFIED BY 'change_me';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, INDEX, ALTER ON commerce360.* TO 'commerce360_app'@'localhost';
GRANT SELECT, INSERT, UPDATE, DELETE, CREATE, INDEX, ALTER ON commerce360.* TO 'commerce360_app'@'%';

-- Read-only user exclusively for the AI Commerce360 Analyst (SELECT only)
CREATE USER IF NOT EXISTS 'commerce360_ro'@'localhost' IDENTIFIED BY 'change_me';
CREATE USER IF NOT EXISTS 'commerce360_ro'@'%' IDENTIFIED BY 'change_me';
GRANT SELECT ON commerce360.* TO 'commerce360_ro'@'localhost';
GRANT SELECT ON commerce360.* TO 'commerce360_ro'@'%';

FLUSH PRIVILEGES;
