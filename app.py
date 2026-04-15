from flask import Flask, render_template, request, redirect, url_for, session,flash
from control import db_fetch, db_insert, db_run
from datetime import datetime
import random 
 
app = Flask(__name__, template_folder="../frontend/templates")
app.secret_key = "secret_key"
db_path = 'my_db.sqlite'
 
 
# --- ROUTES ---
 
@app.route('/')
def accueil():
    # On récupère chaque bâtiment unique présent dans la table SALLE
    query = "SELECT DISTINCT batiment as numero FROM SALLE ORDER BY batiment"
    batiments_dispo = db_fetch(query, all=True)
    
    # On envoie cette liste au template pour générer les cartes
    return render_template('accueil.html', batiment=batiments_dispo)

@app.route('/bat-dispo')
def bat_dispo():
    query = "SELECT DISTINCT batiment as numero FROM SALLE ORDER BY batiment"
    batiments_dispo = db_fetch(query, all=True)
    return render_template('liste-batiment.html', batiment=batiments_dispo)
 
 
@app.route('/salles-dispo-batiments/<int:bat_id>')
def salles_par_batiment(bat_id):
    query = "SELECT id, numero, batiment, type, capacite FROM SALLE WHERE batiment = ?"
    salles = db_fetch(query, (bat_id,), all=True)
    return render_template('salles-dispo-batiments.html', salle=salles)
 
 

@app.route('/details-salle/<salle_id>')
def details_salle(salle_id):
    # 1. Récupérer les informations de la salle
    query = "SELECT * FROM SALLE WHERE id = ?"
    salle_info = db_fetch(query, (salle_id,))
    
    if not salle_info:
        flash("Salle introuvable", "danger")
        return redirect(url_for('accueil'))

    # 2. Gérer la date choisie (récupérée du formulaire GET ou date du jour)
    date_verif = request.args.get('date_verif')
    if not date_verif:
        date_verif = datetime.now().strftime('%Y-%m-%d')

    # 3. Générer le planning pour la journée
    creneaux = []
    heures = range(8, 19)  # De 08:00 à 18:00 (fin à 19h)

    for h in heures:
        h_debut = f"{h:02d}:00"
        h_fin = f"{h+1:02d}:00"
        
        # Format pour correspondre aux DATETIME de la base (ex: 2024-05-20 08:00:00)
        ts_debut = f"{date_verif} {h_debut}:00"

        # Vérifier s'il y a des réservations actives pour ce créneau et ce jour
        query_reserv = """
            SELECT COUNT(*) as nb 
            FROM Reservation 
            WHERE salle_id = ? AND Date_debut = ? AND status = 'active'
        """
        res_count = db_fetch(query_reserv, (salle_id, ts_debut))
        nb_occupants = res_count['nb'] if res_count else 0

        # Simulation d'un cours fixe (aléatoire basé sur la date pour la cohérence)
        # On utilise un "seed" pour que le résultat soit le même si on rafraîchit la page
        random.seed(f"{salle_id}-{date_verif}-{h}")
        est_cours_fixe = random.random() < 0.2  # 20% de chance d'avoir un cours fixe
        
        places_restantes = salle_info['capacite'] - nb_occupants
        
        # Déterminer l'état du créneau
        if est_cours_fixe:
            etat = 'Cours fixe'
            disponible = False
        elif places_restantes <= 0:
            etat = 'Complet'
            disponible = False
        else:
            etat = 'Libre'
            disponible = True

        creneaux.append({
            'debut': h_debut,
            'fin': h_fin,
            'etat': etat,
            'places': f"{places_restantes} places dispo" if not est_cours_fixe else "Indisponible",
            'disponible': disponible
        })

    return render_template('details-salle.html', 
                           salle=salle_info, 
                           creneaux=creneaux, 
                           date_choisie=date_verif)
    
import random
from datetime import datetime

@app.route('/reserve-salle/<salle_id>', methods=['GET', 'POST'])
def reserver(salle_id):
    if 'user_id' not in session:
        flash("Veuillez vous connecter pour réserver.", "warning")
        return redirect(url_for('login'))
    
    # Récupération des infos de la salle
    salle = db_fetch("SELECT * FROM SALLE WHERE id = ?", (salle_id,))
    if not salle:
        return "Salle introuvable", 404

    # --- Pré-remplissage via URL ---
    h_debut_prempli = request.args.get('h', '')  # ex: "09:00"
    date_premplie = request.args.get('d', '')    # ex: "2024-05-20"
    
    h_fin_prempli = ""
    if h_debut_prempli:
        try:
            heure_obj = datetime.strptime(h_debut_prempli, '%H:%M')
            h_fin_prempli = (heure_obj.replace(hour=heure_obj.hour + 1)).strftime('%H:%M')
        except:
            h_fin_prempli = ""

    if request.method == 'POST':
        date = request.form.get('date')
        h_debut = request.form.get('heure_debut')
        h_fin = request.form.get('heure_fin')
        ts_debut = f"{date} {h_debut}:00"

        # VERIFICATION : Reste-t-il de la place ?
        query_check = "SELECT COUNT(*) as nb FROM Reservation WHERE salle_id = ? AND Date_debut = ? AND status = 'active'"
        nb_actuel = db_fetch(query_check, (salle_id, ts_debut))['nb']

        if nb_actuel >= salle['capacite']:
            flash("Désolé, ce créneau est désormais complet.", "danger")
            return redirect(url_for('details_salle', salle_id=salle_id))

        # Insertion de la réservation
        query_insert = """
            INSERT INTO Reservation (id_etudiant, salle_id, Date_debut, Date_fin, status)
            VALUES (?, ?, ?, ?, ?)
        """
        db_insert(query_insert, (
            session['user_id'], 
            salle['id'], 
            ts_debut, 
            f"{date} {h_fin}:00", 
            'active'
        ))
        flash("Réservation confirmée avec succès !", "success")
        return redirect(url_for('details_salle', salle_id=salle_id))

    return render_template('reserve-salle.html', 
                           salle=salle, 
                           h_debut=h_debut_prempli, 
                           h_fin=h_fin_prempli, 
                           date_val=date_premplie)

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        # On récupère les noms définis dans le HTML ci-dessus
        identifiant = request.form.get('id_etudiant')
        password = request.form.get('mot_de_passe')
        
        # Requête SQL filtrant par l'ID de la table Etudiants
        query = "SELECT * FROM Etudiants WHERE id_etudiant = ? AND mot_de_passe = ?"
        user = db_fetch(query, (identifiant, password))
        
        if user:
            # On stocke les infos en session pour s'en servir plus tard
            session['user_id'] = user['id_etudiant']
            session['user_name'] = f"{user['prenom_user']} {user['nom_user']}"
            flash(f"Bienvenue {session['user_name']} !", "success")
            return redirect(url_for('accueil'))
        else:
            flash("Identifiant ou mot de passe incorrect.", "danger")
            
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.clear()
    flash("Vous avez été déconnecté.", "info")
    return redirect(url_for('login'))

# Modifier la route de réservation pour utiliser l'ID de la session
 
 
if __name__ == '__main__':
    app.run(debug=True)
