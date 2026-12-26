-- Create tables


-- Connect to scanner_db
\c scanner_db

CREATE TABLE live_assets (
live_asset_id SERIAL PRIMARY KEY,
live_asset_name VARCHAR(50),
live_asset_uuid VARCHAR(100) UNIQUE,
live_asset_cpu VARCHAR(50),
last_scanned Timestamp
);

INSERT INTO live_assets(live_asset_name, live_asset_uuid, live_asset_cpu, last_scanned)
VALUES ('Scanned Server', '76866C56-SCAN-FAKE-PC-F02F74194D58', 'VPU', CURRENT_TIMESTAMP);

\c itam_db

CREATE TABLE registered_assets(
registered_asset_id SERIAL PRIMARY KEY,
registered_assets_asset_name VARCHAR(50),
registered_asset_uuid VARCHAR(100)
);

INSERT INTO registered_assets (registered_asset_id, registered_assets_asset_name, registered_asset_uuid)
VALUES 
(1, 'Home PC', '76866C56-C561-9EF1-8D3F-F02F74194D58'),
(2, 'Unlisted asset', '76866C56-C561-FAKE-PC-F02F74194D58');

\c itsm_db
CREATE TABLE incidents (
incident_id SERIAL PRIMARY KEY,
incident_details VARCHAR(600),
related_asset_uuid VARCHAR(50) NOT NULL,
status VARCHAR(10) NOT NULL
);

INSERT INTO incidents (incident_id_id, related_asset_uuid, status)
VALUES 
(1, 'PC Slow', '76866C56-C561-9EF1-8D3F-F02F74194D58', 'Closed'),
(2, 'Core shattered', '76866C56-C561-9EF1-8D3F-F02F74194D58', 'Open');