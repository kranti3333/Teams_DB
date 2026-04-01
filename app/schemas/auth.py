from pydantic import BaseModel, EmailStr


class RegisterSchema(BaseModel):

    full_name: str
    email: EmailStr
    mobile_number: str
    password: str
    confirm_password: str