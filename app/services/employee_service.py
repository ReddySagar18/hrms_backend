
import secrets
from datetime import datetime, timedelta

from fastapi import HTTPException
from sqlalchemy import text
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import hash_password
from app.models.employee import Employee
from app.models.department import Department
from app.models.designation import Designation
from app.models.employment_type import EmploymentType
from app.models.team import Team
from app.schemas.employee import EmployeeCreate, EmployeeUpdate
from app.services.email_service import send_email


def validate_employee_references(db: Session, employee_data):
    """Validate optional foreign-key references."""

    if employee_data.department_id is not None:
        department = db.query(Department).filter(
            Department.department_id == employee_data.department_id
        ).first()

        if department is None:
            raise HTTPException(
                status_code=404,
                detail="Department not found"
            )

    if employee_data.designation_id is not None:
        designation = db.query(Designation).filter(
            Designation.id == employee_data.designation_id
        ).first()

        if designation is None:
            raise HTTPException(
                status_code=404,
                detail="Designation not found"
            )

    if employee_data.employment_type_id is not None:
        employment_type = db.query(EmploymentType).filter(
            EmploymentType.id == employee_data.employment_type_id
        ).first()

        if employment_type is None:
            raise HTTPException(
                status_code=404,
                detail="Employment type not found"
            )

    if employee_data.team_id is not None:
        team = db.query(Team).filter(
            Team.team_id == employee_data.team_id
        ).first()

        if team is None:
            raise HTTPException(
                status_code=404,
                detail="Team not found"
            )


def create_employee(db: Session, employee: EmployeeCreate):

    validate_employee_references(db, employee)

    try:
        # Generate a unique employee ID using the database sequence.
        employee_number = db.execute(
            text("SELECT nextval('employee_id_seq')")
        ).scalar()

        employee_id = f"EMP{employee_number:06d}"

        # Generate activation token before saving.
        activation_token = secrets.token_urlsafe(32)

        activation_expiry = (
            datetime.utcnow() + timedelta(hours=24)
        )

        db_employee = Employee(
            employee_id=employee_id,
            first_name=employee.first_name,
            last_name=employee.last_name,
            personal_email=employee.personal_email,
            phone=employee.phone,
            department_id=employee.department_id,
            designation_id=employee.designation_id,
            employment_type_id=employee.employment_type_id,
            team_id=employee.team_id,
            date_of_birth=employee.date_of_birth,
            gender=employee.gender,
            password_hash=None,
            activation_token=activation_token,
            activation_expiry=activation_expiry,
            status="Pending Activation"
        )

        db.add(db_employee)
        db.commit()
        db.refresh(db_employee)

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An employee with this email or employee ID already exists."
        )

    except Exception:
        db.rollback()
        raise

    # Send activation email after the employee is safely saved.
    activation_link = (
        f"{settings.FRONTEND_BASE_URL.rstrip('/')}/activate?"
        f"token={activation_token}"
    )

    try:
        send_email(
            to_email=db_employee.personal_email,
            subject="HRMS - Activate Your Employee Account",
            body=(
                f"Hello {db_employee.first_name},\n\n"
                "Your employee account has been created successfully.\n\n"
                f"Your Employee ID: {db_employee.employee_id}\n\n"
                "Click the link below to activate your account:\n"
                f"{activation_link}\n\n"
                "This link expires in 24 hours.\n\n"
                "Regards,\nHR Team"
            )
        )

    except Exception:
        raise HTTPException(
            status_code=502,
            detail=(
                f"Employee {db_employee.employee_id} was created, "
                "but the activation email could not be sent. "
                "Resend the activation email instead of creating "
                "the employee again."
            )
        )

    return {
        "message": "Employee created successfully. Activation email sent.",
        "employee_id": db_employee.employee_id,
        "status": db_employee.status
    }


def get_all_employees(db: Session):
    return db.query(Employee).all()


def get_employee_by_id(db: Session, employee_id: str):

    employee = (
        db.query(Employee)
        .filter(Employee.employee_id == employee_id)
        .first()
    )

    if employee is None:
        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    return employee


def update_employee(
    db: Session,
    employee_id: str,
    employee: EmployeeUpdate
):

    db_employee = (
        db.query(Employee)
        .filter(Employee.employee_id == employee_id)
        .first()
    )

    if db_employee is None:
        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    update_data = employee.model_dump(exclude_unset=True)

    # Validate only the references supplied for updating.
    validate_employee_references(db, employee)

    try:
        for field, value in update_data.items():
            setattr(db_employee, field, value)

        db.commit()
        db.refresh(db_employee)

        return db_employee

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409,
            detail="An employee with this email already exists."
        )


def delete_employee(db: Session, employee_id: str):

    db_employee = (
        db.query(Employee)
        .filter(Employee.employee_id == employee_id)
        .first()
    )

    if db_employee is None:
        raise HTTPException(
            status_code=404,
            detail="Employee not found"
        )

    db_employee.status = "Inactive"

    db.commit()
    db.refresh(db_employee)

    return {
        "message": "Employee deactivated successfully.",
        "employee_id": db_employee.employee_id,
        "status": db_employee.status
    }


def activate_employee_account(
    db: Session,
    token: str,
    password: str
):

    employee = (
        db.query(Employee)
        .filter(Employee.activation_token == token)
        .first()
    )

    if employee is None:
        raise HTTPException(
            status_code=400,
            detail="Invalid activation link."
        )

    if employee.status != "Pending Activation":
        raise HTTPException(
            status_code=400,
            detail="Employee account is already activated."
        )

    if (
        employee.activation_expiry is None
        or employee.activation_expiry < datetime.utcnow()
    ):
        raise HTTPException(
            status_code=400,
            detail="Activation link has expired."
        )

    try:
        employee.password_hash = hash_password(password)
        employee.status = "Active"
        employee.activation_token = None
        employee.activation_expiry = None

        db.commit()
        db.refresh(employee)

    except Exception:
        db.rollback()
        raise

    return {
        "message": "Account activated successfully.",
        "employee_id": employee.employee_id
    }
