import datetime
from fastapi import Depends, FastAPI, Request
from fastapi.responses import JSONResponse
from pydantic import BaseModel
from sqlalchemy import Column, Integer, String, Boolean, create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from sqlalchemy.exc import IntegrityError

DATABASE_URL = "mysql+pymysql://root:123456@localhost:3306/ecommerce_db"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class ParkingSlotModel(Base):
    __tablename__ = "parking_slots"

    id = Column(Integer, primary_key=True, autoincrement=True)
    slot_code = Column(String(50), nullable=False, unique=True, index=True)
    zone_name = Column(String(255), nullable=False)
    max_weight = Column(Integer, nullable=False)
    is_available = Column(Boolean, default=True, nullable=False)

class ParkingSlotCreate(BaseModel):
    slot_code: str
    zone_name: str
    max_weight: int

app = FastAPI()

@app.post("/parking-slots")
def api_create_parking_slot(slot_in: ParkingSlotCreate, request: Request, db: Session = Depends(get_db)):
    utc_now = datetime.datetime.now(datetime.timezone.utc)
    if not slot_in.slot_code.strip():
        return JSONResponse(status_code=400, content={"statusCode": 400, "message": "Mã vị trí đỗ xe không được để trống", "error": "Bad Request", "data": None, "path": request.url.path, "timestamp": utc_now})
        
    if len(slot_in.zone_name.strip()) < 3:
        return JSONResponse(status_code=400, content={"statusCode": 400, "message": "Tên khu vực phải có tối thiểu 3 ký tự", "error": "Bad Request", "data": None, "path": request.url.path, "timestamp": utc_now})
        
    if slot_in.max_weight <= 0:
        return JSONResponse(status_code=400, content={"statusCode": 400, "message": "Tải trọng tối đa phải là số nguyên lớn hơn 0", "error": "Bad Request", "data": None, "path": request.url.path, "timestamp": utc_now})

    new_slot = ParkingSlotModel(
        slot_code=slot_in.slot_code,
        zone_name=slot_in.zone_name,
        max_weight=slot_in.max_weight
    )
    
    try:
        db.add(new_slot)
        db.commit()
        db.refresh(new_slot)
        
        return JSONResponse(
            status_code=201,
            content={
                "statusCode": 201,
                "message": "Thêm vị trí đỗ xe thành công",
                "error": None,
                "data": {
                    "id": new_slot.id,
                    "slot_code": new_slot.slot_code,
                    "zone_name": new_slot.zone_name,
                    "max_weight": new_slot.max_weight,
                    "is_available": new_slot.is_available
                },
                "path": request.url.path,
                "timestamp": utc_now
            }
        )
        
    except IntegrityError:
        db.rollback() 
        return JSONResponse(status_code=400, content={"statusCode": 400, "message": "Mã vị trí đỗ (slot_code) đã tồn tại trên hệ thống", "error": "Bad Request", "data": None, "path": request.url.path, "timestamp": utc_now})
    except Exception:
        db.rollback()
        return JSONResponse(status_code=500, content={"statusCode": 500, "message": "Lỗi hệ thống khi lưu trữ dữ liệu", "error": "Internal Server Error", "data": None, "path": request.url.path, "timestamp": utc_now})

@app.get("/parking-slots")
def api_get_list_slots(request: Request, db: Session = Depends(get_db)):
    utc_now = datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")
    
    slots = db.query(ParkingSlotModel).all()
    
    data_list = []
    for s in slots:
        data_list.append({
            "id": s.id,
            "slot_code": s.slot_code,
            "zone_name": s.zone_name,
            "max_weight": s.max_weight,
            "is_available": s.is_available
        })
        
    return {
        "statusCode": 200,
        "message": "Lấy danh sách vị trí đỗ thành công",
        "error": None,
        "data": data_list,
        "path": request.url.path,
        "timestamp": utc_now
    }

@app.get("/parking-slots/{slot_id}")
def api_get_slot_detail(slot_id: int, request: Request, db: Session = Depends(get_db)):
    utc_now = datetime.datetime.now(datetime.timezone.utc).isoformat().replace("+00:00", "Z")
    
    target_slot = db.query(ParkingSlotModel).filter(ParkingSlotModel.id == slot_id).first()
    
    if target_slot is None:
        return JSONResponse(
            status_code=404,
            content={
                "statusCode": 404,
                "message": "Parking slot not found",
                "error": "Not Found",
                "data": None,
                "path": request.url.path,
                "timestamp": utc_now
            }
        )
        
    return {
        "statusCode": 200,
        "message": "Lấy thông tin chi tiết thành công",
        "error": None,
        "data": {
            "id": target_slot.id,
            "slot_code": target_slot.slot_code,
            "zone_name": target_slot.zone_name,
            "max_weight": target_slot.max_weight,
            "is_available": target_slot.is_available
        },
        "path": request.url.path,
        "timestamp": utc_now
    }
