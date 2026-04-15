import sqlite3
import json

DBNAME = 'my_db.sqlite'

def initialiser_db():
    conn = sqlite3.connect(DBNAME)
    c = conn.cursor()

    # 1. Création des tables
    c.execute('''
    CREATE TABLE IF NOT EXISTS Etudiants (
        id_etudiant INTEGER PRIMARY KEY AUTOINCREMENT,
        nom_user TEXT NOT NULL,
        prenom_user TEXT NOT NULL,
        email VARCHAR(100) NOT NULL UNIQUE,
        mot_de_passe VARCHAR(15) NOT NULL
    );
    ''')

    c.execute('''
    CREATE TABLE IF NOT EXISTS SALLE (
        id TEXT PRIMARY KEY,
        batiment INTEGER,
        numero INTEGER,
        type TEXT,
        capacite INTEGER
    );
    ''')

    c.execute('''
    CREATE TABLE IF NOT EXISTS Reservation (
        id_reservation INTEGER PRIMARY KEY AUTOINCREMENT,
        id_etudiant INTEGER NULL,
        salle_id TEXT NOT NULL, -- Changé 'numero' en 'salle_id' pour correspondre à SALLE.id
        Date_debut DATETIME NOT NULL,
        Date_fin DATETIME NOT NULL,
        status TEXT NOT NULL,
        FOREIGN KEY (id_etudiant) REFERENCES Etudiants(id_etudiant),
        FOREIGN KEY (salle_id) REFERENCES SALLE(id)
    );
    ''')
    
    c.execute('''
    INSERT OR IGNORE INTO Etudiants (id_etudiant, nom_user, prenom_user, email, mot_de_passe)
    VALUES (1, 'Doe', 'John', 'test@edu.fr', '1234')
    ''')

    # 2. Importation des données du fichier JSON
    try:
        with open('BD_Salle.json', 'r', encoding='utf-8') as f:
            data = json.load(f)
            
        for s in data['salles']:
            # Utilisation de INSERT OR IGNORE pour éviter les doublons si on relance le script
            c.execute('''
                INSERT OR IGNORE INTO SALLE (id, batiment, numero, type, capacite)
                VALUES (?, ?, ?, ?, ?)
            ''', (s['id'], s['batiment'], s['numero_salle'], s['type'], s['capacite']))
        
        conn.commit()
        print("Base de données créée et salles importées avec succès !")
    except FileNotFoundError:
        print("Erreur : Le fichier BD_Salle.json est introuvable.")
    except Exception as e:
        print(f"Une erreur est survenue : {e}")
    finally:
        conn.close()

if __name__ == "__main__":
    initialiser_db()
