"""python will intract with postgresql directly without any Fastapi routs or endpoints"""
import os
from dotenv import  load_dotenv
from sqlalchemy import create_engine,text,Column,String,Integer
from sqlalchemy.orm import DeclarativeBase,sessionmaker

# step 1 :get the url from .env file

load_dotenv()
DATABASE_URL=os.getenv("DATABASE_URL")
print(DATABASE_URL)

# step 2: engine - The road to the database

engine=create_engine(DATABASE_URL)
with engine.connect() as conn:
    version=conn.execute(text("SELECT VERSION()")).scalar()
    print(f"connected to {version.split(",")[0] }")


# .all()    -> gives every row
# .first()    -> gives first row
# .scalar()     -> gives first row first value


# """
# DeclarativeBase is the Parent class from SQLALchemy that turn a normal python class into a database table

# Declartive : You declare(describe) what a table looks like
# Base       : It's the Parent class everything else built on top of this.
# """

class Base(DeclarativeBase):
    pass

class StudentDB(Base):
    __tablename__ = "student_records"
    id      =Column (String, primary_key=True) 
    name    =Column (String(50), nullable=False)
    age     =Column (Integer, nullable=False)
    course  =Column (String(50), nullable=False)
    marks   =Column (Integer, nullable=False)
    email   =Column (String, unique=True, nullable=False)


# Bind=engine -> attach to : create the table inside this database
Base.metadata.create_all(bind=engine)   
print("Table created")

# step 4 :session= one visit,open, do, work, commit, close 
SessionLocal= sessionmaker(bind=engine)

db=SessionLocal()


if db.get(StudentDB, "S001") is None:
    db.add(StudentDB(id="S001",
                     name="Aarav Sharma",
                     age=25,
                     course = "Python",
                     marks=80,
                     email="Arav@example.com"))
    db.commit()

# read it back

# for i in db.query(StudentDB).all():
#     print(i.id,i.name,i.age,i.course,i.email,i.marks)

# update

aarav=db.get(StudentDB,"S001") #aarav= (id="S001",name="aarav",marka=80....)
aarav.course= "Django"
db.commit()
print(aarav.marks)
print(aarav.course)












      

