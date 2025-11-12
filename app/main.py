import csv
import json
import xml.etree.ElementTree as ET
from io import StringIO

import pandas as pd
from fastapi import FastAPI, Body, File, UploadFile, HTTPException
from fastapi.params import Depends
from fastapi.responses import HTMLResponse, JSONResponse
from sqlalchemy.orm import Session

from database import Base, engine, SessionLocal, Product, Params

Base.metadata.create_all(bind=engine)

app = FastAPI()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


@app.get("/", description="Начальная страница.")
def read_root():
    html_content = "<h2>Каталог продукции и ее параметров</h2>"
    return HTMLResponse(content=html_content)


@app.get("/products", description="Выведение всей продукции из БД.")
def get_products(db: Session = Depends(get_db)):
    return db.query(Product).all()


@app.get("/products/{id}", description="Выведение вариации всех параметров товара по его {ID}.")
def get_product(id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == id).first()

    if product is None:
        return JSONResponse(status_code=404, content={"message": "Продукция не найдена"})

    params = db.query(Params).filter(Params.id.in_(product.params)).all()
    return params


@app.post("/products", description="Запрос на добавление товара.")
def create_product(data=Body(), db: Session = Depends(get_db)):
    product = Product(name=data["name"], description=data["description"], params=data["params"])
    db.add(product)
    db.commit()
    db.refresh(product)
    return product


@app.put("/products", description="Запрос на изменение товара.")
def edit_product(data=Body(), db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == data["id"]).first()

    if product is None:
        return JSONResponse(status_code=404, content={"message": "Продукция не найдена"})

    product.name = data["name"]
    product.description = data["description"]
    product.params = data["params"]
    db.commit()
    db.refresh(product)
    return product


@app.delete("/products/{id}", description="Запрос на удаление товара.")
def delete_product(id: int, db: Session = Depends(get_db)):
    product = db.query(Product).filter(Product.id == id).first()

    if product is None:
        return JSONResponse(status_code=404, content={"message": "Продукция не найдена"})

    db.delete(product)
    db.commit()
    return product


@app.get("/params", description="Выведение всех параметров из БД.")
def get_parameters(db: Session = Depends(get_db)):
    return db.query(Params).all()


@app.get("/params/{id}", description="Выведение информации по параметру по его {ID}.")
def get_parameter(id: int, db: Session = Depends(get_db)):
    parameter = db.query(Params).filter(Params.id == id).first()

    if parameter is None:
        return JSONResponse(status_code=404, content={"message": "Продукция не найдена"})

    return parameter


@app.post("/params", description="Запрос на добавление параметров через тело запроса.")
def create_parameter(data=Body(), db: Session = Depends(get_db)):
    parameter = Params(name=data["name"], description=data["description"], dimension=data["dimension"],
                       values=data["values"])
    db.add(parameter)
    db.commit()
    db.refresh(parameter)
    return parameter


@app.post("/params/upload/json", description="Запрос на добавление параметров из JSON-файла.")
def upload_parameters(uploaded_file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not uploaded_file.filename.endswith(".json"):
        raise HTTPException(status_code=400, detail="Требуется JSON-файл")
    file = uploaded_file.file
    with file as f:
        data = json.load(f)

    param = []
    for item in data:
        parameter = Params(
            name=item.get("name"),
            description=item.get("description"),
            dimension=item.get("dimension"),
            values=item.get("values")
        )
        param.append(parameter)

    db.add_all(param)
    db.commit()

    return {"Сообщение": "Записи из Json-файла добавлены в БД."}


@app.post("/params/upload/csv", description="Запрос на добавление параметров из CSV-файла.")
def upload_parameters(uploaded_file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not uploaded_file.filename.endswith(".csv"):
        raise HTTPException(status_code=400, detail="Требуется CSV-файл")

    content = uploaded_file.file.read().decode('utf-8')  # Декодируем байты в строку
    csv_reader = csv.reader(StringIO(content), delimiter=';')
    columns = []

    for row in csv_reader:
        for idx, item in enumerate(row[1:]):
            if len(columns) <= idx:
                columns.append([])
            columns[idx].append(item)

    param = []

    for column in columns:
        parameter = Params(
            name=column[0],
            description=column[1],
            dimension=column[2],
            values=column[3:]
        )
        param.append(parameter)

    db.add_all(param)
    db.commit()

    return {"Сообщение": "Записи из CSV-файла добавлены в БД."}


@app.post("/params/upload/xml", description="Запрос на добавление параметров из XML-файла.")
def upload_parameters(uploaded_file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not uploaded_file.filename.endswith(".xml"):
        raise HTTPException(status_code=400, detail="Требуется XML-файл")

    file = uploaded_file.file
    with file as f:
        tree = ET.parse(f)
        root = tree.getroot()
    params = []

    for child in root:
        name = child.findtext("name")
        description = child.findtext("description")
        dimension = child.findtext("dimension")
        values = [float(v.text) for v in child.iter("value")]

        parameter = Params(
            name=name,
            description=description,
            dimension=dimension,
            values=values
        )
        params.append(parameter)

    db.add_all(params)
    db.commit()

    return {"Сообщение": "Записи из XML-файла добавлены в БД."}


@app.post("/params/upload/xlsx", description="Запрос на добавление параметров из XLSX-файла.")
def upload_parameters(uploaded_file: UploadFile = File(...), db: Session = Depends(get_db)):
    if not uploaded_file.filename.endswith(".xlsx"):
        raise HTTPException(status_code=400, detail="Требуется XLSX-файл")

    df = pd.read_excel(uploaded_file.file)
    descriptions = df.iloc[0]
    dimensions = df.iloc[1]
    values_rows = df.iloc[2:]

    df = df.drop(df.columns[0], axis=1)

    params_to_add = []

    for col_name in df.columns:
        name = col_name.strip()
        description = str(descriptions[col_name])
        dimension = str(dimensions[col_name])
        raw_values = values_rows[col_name].dropna().tolist()
        processed_values = []
        for v in raw_values:
            try:
                processed_values.append(float(v))
            except (ValueError, TypeError):
                processed_values.append(str(v))

        param = Params(
            name=name,
            description=description,
            dimension=dimension,
            values=processed_values
        )
        params_to_add.append(param)

    db.add_all(params_to_add)
    db.commit()

    return {"Сообщение": "Записи из XLSX-файла добавлены в БД."}


@app.put("/params", description="Запрос на изменение полей параметра.")
def edit_parameter(data=Body(), db: Session = Depends(get_db)):
    parameter = db.query(Params).filter(Params.id == data["id"]).first()

    if parameter is None:
        return JSONResponse(status_code=404, content={"message": "Параметр не найден."})

    parameter.name = data["name"]
    parameter.description = data["description"]
    parameter.dimension = data["dimension"]
    parameter.values = data["values"]

    db.commit()
    db.refresh(parameter)
    return parameter


@app.delete("/params/{id}", description="Запрос на удаление полей параметра.")
def delete_parameter(id: int, db: Session = Depends(get_db)):
    parameter = db.query(Params).filter(Params.id == id).first()

    if parameter is None:
        return JSONResponse(status_code=404, content={"message": "Параметр не найден."})

    db.delete(parameter)
    db.commit()
    return parameter
