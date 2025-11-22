import tornado.web
import json
import asyncio
from pymongo import AsyncMongoClient

# Connessione al database
client = AsyncMongoClient("mongodb://localhost:27017")
db = client["publisher_db"]
publishers_collection = db["publishers"]
books_collection = db["books"]


class PublishersHandler(tornado.web.RequestHandler):
    async def get(self, pub_id=None):
        """Gestisce tutte le operazioni sui publishers"""

    def get(self, publisher_id=None):
        """GET /publishers o GET /publishers/{id}"""
        self.set_header("Content-Type", "application/json")

        # Singolo publisher
        if publisher_id:
            publisher = publishers_collection.find_one({"_id": publisher_id})

            if publisher:
                publisher["_id"] = str(publisher["_id"])
                self.set_status(200)
                self.write(publisher)
            else:
                self.set_status(404)
                self.write({"error": "Casa editrice non trovata"})

        # Tutti i publishers con filtri
        else:
            filtro = {}

            # Filtri opzionali
            name = self.get_argument("name", None)
            if name:
                filtro["name"] = {"$regex": name, "$options": "i"}

            country = self.get_argument("country", None)
            if country:
                filtro["country"] = {"$regex": country, "$options": "i"}

            # Cerco nel database
            publishers = list(publishers_collection.find(filtro))

            # Converto _id in stringhe
            for pub in publishers:
                pub["_id"] = str(pub["_id"])

            self.set_status(200)
            self.write({"publishers": publishers, "count": len(publishers)})

    def post(self):
        """POST /publishers - Crea nuovo publisher"""
        self.set_header("Content-Type", "application/json")

        # Leggo il body JSON
        try:
            data = tornado.escape.json_decode(self.request.body)
        except:
            self.set_status(400)
            self.write({"error": "Body JSON non valido"})
            return

        # Controllo campi obbligatori
        if "name" not in data or "founded_year" not in data or "country" not in data:
            self.set_status(400)
            self.write({"error": "Campi 'name', 'founded_year' e 'country' obbligatori"})
            return

        # Inserisco nel database
        nuovo_publisher = {
            "name": data["name"],
            "founded_year": data["founded_year"],
            "country": data["country"]
        }
        risultato = publishers_collection.insert_one(nuovo_publisher)

        self.set_status(201)
        self.write({
            "message": "Casa editrice creata",
            "publisher": {
                "_id": str(risultato.inserted_id),
                "name": data["name"],
                "founded_year": data["founded_year"],
                "country": data["country"]
            }
        })

    def put(self, publisher_id):
        """PUT /publishers/{id} - Aggiorna publisher"""
        self.set_header("Content-Type", "application/json")

        # Leggo il body
        try:
            data = tornado.escape.json_decode(self.request.body)
        except:
            self.set_status(400)
            self.write({"error": "Body JSON non valido"})
            return

        # Preparo aggiornamenti
        aggiornamenti = {}
        if "name" in data:
            aggiornamenti["name"] = data["name"]
        if "founded_year" in data:
            aggiornamenti["founded_year"] = data["founded_year"]
        if "country" in data:
            aggiornamenti["country"] = data["country"]

        if not aggiornamenti:
            self.set_status(400)
            self.write({"error": "Nessun campo da aggiornare"})
            return

        # Aggiorno
        risultato = publishers_collection.update_one(
            {"_id": publisher_id},
            {"$set": aggiornamenti}
        )

        if risultato.matched_count == 0:
            self.set_status(404)
            self.write({"error": "Casa editrice non trovata"})
            return

        # Recupero il publisher aggiornato
        publisher = publishers_collection.find_one({"_id": publisher_id})
        publisher["_id"] = str(publisher["_id"])

        self.set_status(200)
        self.write({"message": "Casa editrice aggiornata", "publisher": publisher})

    def delete(self, publisher_id):
        """DELETE /publishers/{id} - Elimina publisher"""
        self.set_header("Content-Type", "application/json")

        # Elimino prima tutti i libri
        books_collection.delete_many({"publisher_id": publisher_id})

        # Elimino il publisher
        risultato = publishers_collection.delete_one({"_id": publisher_id})

        if risultato.deleted_count > 0:
            self.set_status(204)
        else:
            self.set_status(404)
            self.write({"error": "Casa editrice non trovata"})


class BookHandler(tornado.web.RequestHandler):
    """Gestisce tutte le operazioni sui libri"""

    def get(self, publisher_id, book_id=None):
        """GET /publishers/{id}/books o GET /publishers/{id}/books/{book_id}"""
        self.set_header("Content-Type", "application/json")

        # Verifico che il publisher esista
        if not publishers_collection.find_one({"_id": publisher_id}):
            self.set_status(404)
            self.write({"error": "Casa editrice non trovata"})
            return

        # Singolo libro
        if book_id:
            book = books_collection.find_one({
                "_id": book_id,
                "publisher_id": publisher_id
            })

            if book:
                book["_id"] = str(book["_id"])
                self.set_status(200)
                self.write(book)
            else:
                self.set_status(404)
                self.write({"error": "Libro non trovato"})

        # Tutti i libri con filtri
        else:
            filtro = {"publisher_id": publisher_id}

            # Filtri opzionali
            title = self.get_argument("title", None)
            if title:
                filtro["title"] = {"$regex": title, "$options": "i"}

            author = self.get_argument("author", None)
            if author:
                filtro["author"] = {"$regex": author, "$options": "i"}

            genre = self.get_argument("genre", None)
            if genre:
                filtro["genre"] = {"$regex": genre, "$options": "i"}

            # Cerco nel database
            books = list(books_collection.find(filtro))

            # Converto _id in stringhe
            for book in books:
                book["_id"] = str(book["_id"])

            self.set_status(200)
            self.write({"books": books, "count": len(books)})

    def post(self, publisher_id):
        """POST /publishers/{id}/books - Crea nuovo libro"""
        self.set_header("Content-Type", "application/json")

        # Verifico che il publisher esista
        if not publishers_collection.find_one({"_id": publisher_id}):
            self.set_status(404)
            self.write({"error": "Casa editrice non trovata"})
            return

        # Leggo il body
        try:
            data = tornado.escape.json_decode(self.request.body)
        except:
            self.set_status(400)
            self.write({"error": "Body JSON non valido"})
            return

        # Controllo campi obbligatori
        if "title" not in data or "author" not in data or "genre" not in data or "year" not in data:
            self.set_status(400)
            self.write({"error": "Campi 'title', 'author', 'genre' e 'year' obbligatori"})
            return

        # Inserisco nel database
        nuovo_libro = {
            "publisher_id": publisher_id,
            "title": data["title"],
            "author": data["author"],
            "genre": data["genre"],
            "year": data["year"]
        }
        risultato = books_collection.insert_one(nuovo_libro)

        self.set_status(201)
        self.write({
            "message": "Libro aggiunto",
            "book": {
                "_id": str(risultato.inserted_id),
                "title": data["title"],
                "author": data["author"],
                "genre": data["genre"],
                "year": data["year"],
                "publisher_id": publisher_id
            }
        })

    def put(self, publisher_id, book_id):
        """PUT /publishers/{id}/books/{book_id} - Aggiorna libro"""
        self.set_header("Content-Type", "application/json")

        # Leggo il body
        try:
            data = tornado.escape.json_decode(self.request.body)
        except:
            self.set_status(400)
            self.write({"error": "Body JSON non valido"})
            return

        # Preparo aggiornamenti
        aggiornamenti = {}
        if "title" in data:
            aggiornamenti["title"] = data["title"]
        if "author" in data:
            aggiornamenti["author"] = data["author"]
        if "genre" in data:
            aggiornamenti["genre"] = data["genre"]
        if "year" in data:
            aggiornamenti["year"] = data["year"]

        if not aggiornamenti:
            self.set_status(400)
            self.write({"error": "Nessun campo da aggiornare"})
            return

        # Aggiorno
        risultato = books_collection.update_one(
            {"_id": book_id, "publisher_id": publisher_id},
            {"$set": aggiornamenti}
        )

        if risultato.matched_count == 0:
            self.set_status(404)
            self.write({"error": "Libro non trovato"})
            return

        # Recupero il libro aggiornato
        book = books_collection.find_one({"_id": book_id})
        book["_id"] = str(book["_id"])

        self.set_status(200)
        self.write({"message": "Libro aggiornato", "book": book})

    def delete(self, publisher_id, book_id):
        """DELETE /publishers/{id}/books/{book_id} - Elimina libro"""
        self.set_header("Content-Type", "application/json")

        # Elimino il libro
        risultato = books_collection.delete_one({
            "_id": book_id,
            "publisher_id": publisher_id
        })

        if risultato.deleted_count > 0:
            self.set_status(204)
        else:
            self.set_status(404)
            self.write({"error": "Libro non trovato"})


def make_app():
    return tornado.web.Application([
        (r"/publishers", PublishersHandler),
        (r"/publishers/([^/]+)", PublishersHandler),
        (r"/publishers/([^/]+)/books", BookHandler),
        (r"/publishers/([^/]+)/books/([^/]+)", BookHandler),
    ], debug=True)


async def main(shutdown_event):
    app = make_app()
    app.listen(8889)
    print("Server in ascolto su http://localhost:8888")
    await shutdown_event.wait()
    print("Shutdown ricevuto, chiusura server...")


if __name__ == "__main__":
    shutdown_event = asyncio.Event()
    try:
        asyncio.run(main(shutdown_event))
    except KeyboardInterrupt:
        shutdown_event.set()
