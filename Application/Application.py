from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse, StreamingResponse
from pathlib import Path
import os
import io
import psycopg2
from psycopg2.extras import RealDictCursor
from pydantic import BaseModel
from datetime import datetime

app = FastAPI()
BASE_DIR = Path(__file__).resolve().parent

class AssetPayLoad(BaseModel):
    sysName: str
    sysId: str
    sysCPU: str
    recorded_at: datetime | None = None

SCANNER_CONFIG = {
    "host": "127.0.0.1",
    "database": "scanner_db",
    "user": "postgres",
    "password": "admin", # Ensure this matches your actual password
    "port": "5432"
}

CMDB_CONFIG = {
    "host": "127.0.0.1",
    "database": "itam_db",
    "user": "postgres",
    "password": "admin", # Ensure this matches your actual password
    "port": "5432"
}

INCIDENT_CONFIG = {
    "host": "127.0.0.1",
    "database": "itsm_db",
    "user": "postgres",
    "password": "admin", # Ensure this matches your actual password
    "port": "5432"
}

def mlem(config, DBQuery, params=None):
    conn = None
    cur = None
    try:
        conn = psycopg2.connect(**config)
        cur = conn.cursor(cursor_factory=RealDictCursor)

        cur.execute(DBQuery, params)
        records = cur.fetchall()

        cur.close()
        conn.close()

        return records
    
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()


@app.get("/")
async def root():
    return FileResponse(BASE_DIR / "index.html")
    return {"message": "Hello World"}
    

@app.get("/api/view")
async def get_results():
    try:

        records = mlem(SCANNER_CONFIG, "SELECT * FROM live_assets;")

        return {"count": len(records), "data": records}

    except Exception as e:
        print("Error")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/itam")
async def get_results():
    try:
        
        records = mlem(CMDB_CONFIG, "SELECT * FROM registered_assets;")

        return {"count": len(records), "data": records}

    except Exception as e:
        print("Error")
        raise HTTPException(status_code=500, detail=str(e))



@app.get("/api/incident")
async def get_results():
    try:

        records = mlem(INCIDENT_CONFIG, "SELECT * FROM incidents;")

        return {"count": len(records), "data": records}

    except Exception as e:
        print("Error")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/incidents")
async def get_results(uuid: str):
    try:
        #clean_uuid = uuid.strip()
        query = """SELECT * FROM incidents WHERE (related_asset_uuid) = %s;"""
        records = mlem(INCIDENT_CONFIG, query, (uuid,))
        
        return {"count": len(records), "data": records}

    except Exception as e:
        print("Error")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/api/magic")
async def get_results():
    try:

        itsm_results = mlem(INCIDENT_CONFIG, "SELECT * FROM incidents;")

        itam_results =  mlem(CMDB_CONFIG, "SELECT * FROM registered_assets;")

        scanner_results = mlem(SCANNER_CONFIG, "SELECT * FROM live_assets;")

        #Combine

        records = []

        # Create a lookup table
        scanner_lookup = {} #look up
        for row in scanner_results: #FOR EVERY ROW
            uid = str(row.get("live_asset_uuid", "")).strip().lower() #Strip THIS VALUE
            if uid: #If the value is found
                scanner_lookup[uid] = row #ADD THIS TO LOOKUP

        for itam_result in itam_results:
            uid = str(itam_result.get("registered_asset_uuid", "")).strip().lower()
            scanner_row = scanner_lookup.pop(uid, None) if uid else None #CHECK AGAINST DICTIONARY
            
            if scanner_row: #IF ROW
                records.append({
                    "uuid": uid,
                    "name": itam_result.get("registered_assets_asset_name"),
                    "scanned at": scanner_row.get("last_scanned"),
                    "Status": "No remedy needed",
                })

            elif not scanner_row:
                records.append({
                    "uuid": itam_result.get("registered_asset_uuid"),
                    "name": itam_result.get("registered_assets_asset_name"),
                    "scanned at": "Asset has not been scanned",
                    "Status": "Asset is inactive or blocked by firewall",
                })

        for unlisted_aseet in scanner_lookup.values():
            records.append({
                "uuid": unlisted_aseet.get("live_asset_uuid"),
                "name": unlisted_aseet.get("live_asset_name"),
                "scanned at": unlisted_aseet.get("last_scanned"),
                "Status": "Asset is not registered in CMDB",
            })

        return {"count": len(records), "data": records}

    except Exception as e:
        print("Error" + e)
        raise HTTPException(status_code=500, detail=str(e))



#USED BY POWERSHELL
@app.post("/api/add")
def create_result(payload: AssetPayLoad):
    conn = None
    cur = None
    #recorded_time = payload.recorded_at or datetime.utcnow()
    try:
        #Use Scanner config
        conn = psycopg2.connect(**SCANNER_CONFIG)
        cur = conn.cursor(cursor_factory=RealDictCursor)
        cur.execute(
            """
            INSERT INTO live_assets (live_asset_name, live_asset_uuid, live_asset_cpu, last_scanned)
            VALUES (%s, %s, %s, %s)
            ON CONFLICT (live_asset_uuid) DO UPDATE
            SET
                live_asset_name = EXCLUDED.live_asset_name,
                live_asset_cpu = EXCLUDED.live_asset_cpu,
                last_scanned = EXCLUDED.last_scanned
            RETURNING *;
            """,
            (payload.sysName, payload.sysId, payload.sysCPU, payload.recorded_at),
        )
        created = cur.fetchone()
        conn.commit()
        return {"status": "inserted", "data": created}
    except Exception as e:
        if conn:
            conn.rollback()
        raise HTTPException(status_code=500, detail=str(e))
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()