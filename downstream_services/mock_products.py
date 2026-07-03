import asyncio 
import uvicorn 
from fastapi import FastAPI , HTTPException

app = FastAPI(title="Mock Products Service") 

PRODUCTS = {
    "1" : {"id" : "1", "name": "Mechanical Keyboard","price":129.99, "stock": 50},
    "2" : {"id" : "2", "name" : "Wireless Mouse", "price":25.50, "stock": 200},
    "3" : {"id" : "3", "name" : "USB-C Hub", "price":49.99, "stock": 150},
    "4" : {"id" : "4", "name": "Gaming Headset", "price": 79.99, "stock": 80},
    "5" : {"id" : "5", "name": "Monitor", "price": 349.99, "stock": 30}
}

@app.get("/products")
async def get_Products():

    await asyncio.sleep(0.15) 
    return {"products": list(PRODUCTS.values()) ,"count": len(PRODUCTS) }

@app.get("/products/{product_id}")
async def get_product(product_id: str):
    await asyncio.sleep(0.15)

    product = PRODUCTS.get(product_id)

    if not product: 
        #from fastapi import HTTPExcpetion 
        raise HTTPException(status_code=404, detail="Products not found")
    return product 

if __name__ == "__main__":
    uvicorn.run("mock_products:app", host="0.0.0.0" , port=8001 ,reload=True)
    