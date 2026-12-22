

from fastapi import APIRouter, Depends , HTTPException
from sqlalchemy.orm import Session

from app.db.database import get_db
from app.schemas.asset import AssetCreate, AssetResponse , AssetUpdate , AssetAssign ,AssetReturn, AssetReplace
from app.services.asset_service import (
    create_asset,
    get_all_assets,
    get_asset_by_id,
    update_asset,
    retire_asset,
    assign_asset_to_employee,
    return_asset,
    replace_asset,
    get_employee_assets
    
)
from app.dependencies.auth import require_role, require_roles


router = APIRouter(
    prefix="/assets",
    tags=["Assets"]
)

#post assets 
@router.post("/", response_model=AssetResponse)
def create_new_asset(
    asset: AssetCreate,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_role("HR"))
):
    return create_asset(db, asset)

#get all assets 
@router.get("/", response_model=list[AssetResponse])
def get_assets(
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_role("HR"))
):
    return get_all_assets(db)

#get asset by id 
@router.get("/{asset_id}", response_model=AssetResponse)
def get_asset(
    asset_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_role("HR"))
):
    return get_asset_by_id(db, asset_id)

#update asset 
@router.patch("/{asset_id}", response_model=AssetResponse)
def update_asset_route(
    asset_id: str,
    asset_data: AssetUpdate,
    db: Session = Depends(get_db),
    current_user: dict=Depends(require_role("HR"))
):
    asset = update_asset(db, asset_id, asset_data)

    if not asset:
        raise HTTPException(
            status_code=404,
            detail="Asset not found"
        )

    return asset


# retire asset
@router.patch("/{asset_id}/retire", response_model=AssetResponse)
def retire_asset_route(
    asset_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_role("HR"))
):
    asset, error = retire_asset(db, asset_id)
    if error == "Asset not found":
       raise HTTPException(status_code=404, detail=error)

    if error:
       raise HTTPException(status_code=400, detail=error)


   
    return asset
@router.post("/{asset_id}/assign", response_model=AssetResponse)
def assign_asset_route(
    asset_id: str,
    data: AssetAssign,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_role("HR"))
):
    return assign_asset_to_employee(
        db,
        asset_id,
        data.employee_id
    )


    


@router.post("/return", response_model=AssetResponse)
def return_asset_route(
    data: AssetReturn,
    
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_role("HR"))
):
    asset, error = return_asset(db, data.asset_id, data.employee_id)

    if error in [
        "Asset not found",
        "Employee not found"
    ]:
        raise HTTPException(
            status_code=404,
            detail=error
        )
    if error:
        raise HTTPException(status_code=400, detail=error)

    return asset
#asset replace 
@router.post("/replace", response_model=AssetResponse)
def replace_asset_route(
    data: AssetReplace,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_role("HR"))
):
    asset, error = replace_asset(
        db,
        data.old_asset_id,
        data.new_asset_id,
        data.employee_id
    )

    if error in [
        "Old asset not found",
        "New asset not found",
        "Employee not found"
    ]:
        raise HTTPException(status_code=404, detail=error)

    if error:
        raise HTTPException(status_code=400, detail=error)

    return asset

@router.get("/employee/{employee_id}", response_model=list[AssetResponse])
def get_employee_assets_route(
    employee_id: str,
    db: Session = Depends(get_db),
    current_user: dict = Depends(require_roles("HR", "Employee"))
):
    if current_user["role"] != "HR" and current_user["employee_id"] != employee_id:
        raise HTTPException(status_code=403, detail="You can only view your own assets.")
    return get_employee_assets(
        db,
        employee_id
    )