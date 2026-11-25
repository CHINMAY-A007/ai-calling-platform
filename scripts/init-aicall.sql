CREATE ROLE aicall_app WITH LOGIN PASSWORD 'aicall_app'; GRANT ALL PRIVILEGES ON DATABASE aicall TO aicall_app; ALTER DATABASE aicall OWNER TO aicall_app;
