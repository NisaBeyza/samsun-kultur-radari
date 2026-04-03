from sqlalchemy import Column, Integer, String, Text
from app.database import Base

class Event(Base):
    __tablename__ = "events"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False)
    category = Column(String, nullable=False)
    date = Column(String, nullable=False)
    venue = Column(String, nullable=False)
    description = Column(Text, nullable=False)