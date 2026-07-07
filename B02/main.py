import datetime
from typing import Any, Optional
from fastapi import FastAPI, Depends, HTTPException, Request, status
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError

from database import engine, Base, get_db
from models import SmartHomePlanModel

Base.metadata.create_all(bind=engine)

app = FastAPI(title="Smart Home Plan Management System")


class SmartHomePlanCreate(BaseModel):
    plan_code: str = Field(..., min_length=1)
    plan_name: str
    device_quantity: int
    price: float

    @field_validator("plan_name")
    @classmethod
    def validate_plan_name(cls, value: str) -> str:
        if not value or not value.strip():
            raise ValueError("Tên gói thiết bị không được phép để rỗng")
        return value.strip()

    @field_validator("device_quantity")
    @classmethod
    def validate_device_quantity(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("Số lượng thiết bị đi kèm phải là số nguyên lớn hơn 0")
        return value

    @field_validator("price")
    @classmethod
    def validate_price(cls, value: float) -> float:
        if value <= 0:
            raise ValueError("Đơn giá gói sản phẩm phải là kiểu số thực lớn hơn 0")
        return value

def format_api_response(
    status_code: int, 
    message: str, 
    path: str, 
    data: Optional[Any] = None, 
    error: Optional[str] = None
) -> dict:
    return {
        "statusCode": status_code,
        "message": message,
        "error": error,
        "data": data,
        "path": path,
        "timestamp": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    }

@app.exception_handler(HTTPException)
async def custom_http_exception_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content=format_api_response(
            status_code=exc.status_code,
            message=str(exc.detail),
            error="Not Found" if exc.status_code == 404 else "Bad Request",
            data=None,
            path=request.url.path
        )
    )

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    errors = exc.errors()
    error_message = errors[0]["msg"] if errors else "Dữ liệu đầu vào không hợp lệ"
    
    if "Value error, " in error_message:
        error_message = error_message.replace("Value error, ", "")

    return JSONResponse(
        status_code=status.HTTP_400_BAD_REQUEST,
        content=format_api_response(
            status_code=400,
            message=error_message,
            error="Bad Request",
            data=None,
            path=request.url.path
        )
    )

@app.post("/smart-home-plans", status_code=status.HTTP_201_CREATED)
def create_smart_home_plan(request: Request, payload: SmartHomePlanCreate, db: Session = Depends(get_db)):
    try:
        existing_plan = db.query(SmartHomePlanModel).filter(SmartHomePlanModel.plan_code == payload.plan_code).first()
        if existing_plan:
            raise HTTPException(status_code=400, detail="Plan code already exists")

        new_plan = SmartHomePlanModel(
            plan_code=payload.plan_code,
            plan_name=payload.plan_name,
            device_quantity=payload.device_quantity,
            price=payload.price
        )
        db.add(new_plan)
        db.commit()
        db.refresh(new_plan)

        return format_api_response(
            status_code=201,
            message="Thêm vị trí đỗ xe thành công", 
            path=request.url.path,
            data={
                "id": new_plan.id,
                "plan_code": new_plan.plan_code,
                "plan_name": new_plan.plan_name,
                "device_quantity": new_plan.device_quantity,
                "price": new_plan.price
            }
        )
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400, detail="Plan code already exists")
    except HTTPException as http_exc:
        raise http_exc
    except Exception as e:
        print(e)
        db.rollback()
        return JSONResponse(
            status_code=500,
            content=format_api_response(
                status_code=500,
                message="Hệ thống cơ sở dữ liệu xảy ra sự cố, tác vụ đã được hoàn tác",
                error="Internal Server Error",
                path=request.url.path
            )
        )

@app.get("/smart-home-plans")
def get_all_smart_home_plans(request: Request, db: Session = Depends(get_db)):
    plans = db.query(SmartHomePlanModel).all()
    data_list = [
        {
            "id": p.id, 
            "plan_code": p.plan_code, 
            "plan_name": p.plan_name, 
            "device_quantity": p.device_quantity, 
            "price": p.price
        } for p in plans
    ]
    return format_api_response(
        status_code=200, 
        message="Lấy danh sách thành công", 
        path=request.url.path, 
        data=data_list
    )

@app.get("/smart-home-plans/{plan_id}")
def get_smart_home_plan_detail(request: Request, plan_id: int, db: Session = Depends(get_db)):
    plan = db.query(SmartHomePlanModel).filter(SmartHomePlanModel.id == plan_id).first()
    if not plan:
        raise HTTPException(status_code=404, detail="Plan not found")

    return format_api_response(
        status_code=200, 
        message="Lấy thông tin chi tiết thành công",
        path=request.url.path,
        data={
            "id": plan.id,
            "plan_code": plan.plan_code,
            "plan_name": plan.plan_name,
            "device_quantity": plan.device_quantity,
            "price": plan.price
        }
    )