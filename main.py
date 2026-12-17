




# part 1 :LOAD DATABASE URL FROM .env file


from dotenv import load_dotenv
import os
load_dotenv()
DATABASE_URL = os.getenv("DATABASE_URL")
# print(DATABASE_URL)

# part 2 : Create the engine (Connect to postgreSql)

from sqlalchemy import create_engine,text,Column,String,Integer

engine = create_engine(DATABASE_URL)
with engine.connect() as conn:
    version=conn.execute(text(" select version()")).scalar()
    print(f"the connect is {version.split(",")[0]}")

# part 3 : Create Base and SssionlLocal
from sqlalchemy.orm import DeclarativeBase,sessionmaker

class Base(DeclarativeBase):
    pass

SessionLocal = sessionmaker(bind=engine)
db=SessionLocal()

# part 4 : Create StudentDB Table

class StudentDB(Base):
    __tablename__ = "student_records"
    id      =Column (String, primary_key=True) 
    name    =Column (String(50), nullable=False)
    age     =Column (Integer, nullable=False)
    course  =Column (String(50), nullable=False)
    marks   =Column (Integer, nullable=False)
    email   =Column (String, unique=True, nullable=False)

#  Bind=engine -> every Session travel to this road
Base.metadata.create_all(bind=engine)    
print("Table ready...")


# part 5 : Pydantic schemas for input (Student create, Student Update)

from pydantic import BaseModel,Field,EmailStr,field_validator,computed_field,ConfigDict
from fastapi import HTTPException,Query

class StudentCreate(BaseModel): #pydantic model
    id:str=Field(...,examples=["S001"])
    name:str=Field(...,max_length=50,min_length=2)
    age:int=Field(...,gt=0,lt=100)
    email:EmailStr 
    course:str=Field(...,max_length=50,min_length=2)
    marks:int=Field(...,ge=0,le=100)

    @field_validator("name")
    @classmethod
    def check_name(cls,value):
        if not value.replace(" ","").isalpha():
            raise ValueError("Name must contain only letters and spaces")
        return value.title()

class StudentUpdate(BaseModel):  #pydantic model
    
    name:str |None=Field(None,max_length=50,min_length=2)
    age:int |None=Field(None,gt=0,lt=100)
    email:EmailStr |None = None
    course:str |None=Field(None,max_length=50,min_length=2)
    marks:int |None=Field(None,ge=0,le=100)

    @field_validator("name")
    @classmethod
    def check_name(cls,value):
        if not value.replace(" ","").isalpha():
            raise ValueError("Name must contain only letters and spaces")
        return value.title()

# part 6 :Pydantic schemas for output(Studentresponce,studentpage,message)
# from_atributs = True  lets pydantic read student.marks (an object) not only student["marks"]

class StudentResponse(StudentCreate):
    model_config = ConfigDict(from_atributs=True)

    @computed_field
    @property
    def grade(self)->str:
        if self.marks >= 90:
            return "A+"
        elif self.marks >=80:
            return "A"
        elif self.marks >=70:
            return "B"
        elif self.marks >=60:
            return "C"
        else:
            return "FAIL"




# part 7 : get_db()- one session per request

# open a session , gives it to the endpoint , always closes it, replaces load_data/save_data

# Opens a session, pause at yield while the endpoint does its work and once the endpoint complited it's work the session will be closed

def get_db():
    db=SessionLocal()
    try:
        yield db
    finally:
        db.close()    

# part 8 : create the firstapi app


from fastapi import FastAPI,Path,Depends
from sqlalchemy.orm import Session
from fastapi.middleware.cors import CORSMiddleware
app=FastAPI()
app.add_middleware(
    CORSMiddleware,
    allow_origins = ["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)



# part 9 : Get one student

# Depends(get_db) means: "Before running this endpoint , run the get_db() function  and give me what it returns"



@app.get("/student/{student_id}",response_model=StudentResponse ,tags=["GET ROUTE"])
def get_student(
    student_id:str=Path(...,description="The id of the student"),
    db:Session=Depends(get_db)
):
    student=db.get(StudentDB,student_id) #select ... where id ="S001"
    if student is None:
        raise HTTPException(status_code=404,detail=f"student with the id {student_id}not found")
    return student  

#part 10 : POST - Create a student
from sqlalchemy.exc import IntegrityError

@app.post("/CreateStudent",response_model=StudentResponse,status_code=201,tags=["POST ROUTE"])
def create_student(
    student:StudentCreate,
    db:Session=Depends(get_db)):
    if db.get(StudentDB,student.id) :
        raise HTTPException(status_code=400,detail=f"Student with id {student.id} already exist")
    
    new_student=StudentDB(**student.model_dump())
    db.add(new_student)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=400,detail=f" email is {student.email} already used by another student")
    db.refresh(new_student)
    return new_student

#part 11 : Put - update a student
@app.put("/UpdateStudent/{student_id}",tags=["PUT ROUTE"])
def update_student(student_update:StudentUpdate,
                   student_id:str=Path(..., description="The id of the student"),
                   db:Session=Depends(get_db)):
    student=db.get(StudentDB,student_id)
    if student is None:
        raise HTTPException(status_code=404,detail=f"student with id {student_id} not exist")
    
    changes=student_update.model_dump(exclude_unset=True)  # only field sent course = python

    for key,value in changes.items():
        setattr(student,key,value)

    try:
        db.commit()

    except IntegrityError:
        db.rollback() #calcels everything the session did sence the last commit()
        raise HTTPException(status_code=400, detail=f"email {student.email} already used by another student")        

    db.refresh(student)
    return student


# part 12 : DELETE - remove a student
@app.delete("/DeleteStudent/{student_id}",tags=["DELETE ROUTE"])
def delete_student(student_id:str=Path(..., description="The id of the student"),
                   db:Session=Depends(get_db)):
    
    student = db.get(StudentDB,student_id)
    if student is None:
        raise HTTPException(status_code=404,detail=f"student with id {student_id} not exist")

    db.delete(student)
    db.commit()
    return {"message": f"student {student_id } delete successfully"}


# part 13 : get all students (filter+sort+paginate )
from sqlalchemy import func

SORT_FIELDS = ["marks", "age", "name"]
SORT_ORDER  = ["asc", "desc"]


@app.get("/students",tags=["GET ROUTE"])
def get_all(
    course :str | None = Query(None,description="show ownly student in this class",examples=["python"]),
    sort_by : str = Query(None, description="Sort by marks, name, age",examples=["marks"]),
    order : str = Query("asc", description="asc or desc", examples=["asc", "desc"]),
    page:int = Query(1, ge=1, description="Which page you want (start from 1)"), 
    limit:int = Query(2, ge=1, le=100 , description= "How many students on one page (1 to 100)"),
    db:Session=Depends(get_db)
):
    if sort_by is not None and sort_by not in SORT_FIELDS:
        raise HTTPException(status_code=400,detail=f"invalid sort_by {sort_by}, choose from {SORT_FIELDS}")

    if order not in SORT_ORDER:
        raise  HTTPException(status_code=400,detail=f"invalid sort_by {order}, choose from {SORT_ORDER}")

    query = db.query(StudentDB) # select * from student_records

    if course:    # where ->select * from student_records where course= "python"
        query = query.filter(func.lower(StudentDB.course) ==course.lower())

    total_students = query.count()

    if sort_by:
        column = getattr(StudentDB,sort_by) #"marks " ->StudentDB.marks 

        if order == "desc":
            query = query.order_by(column.desc())  
        else:
            query = query.order_by(column.asc())    
    else:
        query =query.order_by(StudentDB.id)    # fixid order so pages never repert 

    start = (page-1) * limit  #page =2, limit =2 then start =2
    students = query.offset(start).limit(limit).all()

    return {
        "page" : page ,
        "limit" : limit ,
        "total_students" :total_students ,
        "students" : students
    }





    




















