import customtkinter as ctk
import ctypes
from tkinter import ttk, messagebox
from PIL import Image, ImageDraw, ImageFont, ImageOps
import os
import sys
import math
import json
from datetime import datetime, timedelta
import uuid

class HubPlanning(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("MJCF - Hub de Planning Hebdo")
        self.geometry("1200x800")

        # --- Configuration de l'icône ---
        try:
            icone_path = self.resource_path("logo.ico")
            
            # 1. Icône en haut à gauche de la fenêtre
            self.iconbitmap(icone_path)
            
            # 2. Forcer l'icône dans la barre des tâches Windows
            # (Crée un ID unique pour que Windows détache l'app de l'icône Python par défaut)
            myappid = 'mjcf.hubplanning.hebdo.1.0' 
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(myappid)
        except Exception as e:
            print(f"L'icône n'a pas pu être chargée : {e}")

        self.adresses_par_section = {
            "Lille": ["Local : 12 rue de Trévise", "Pont-de-Bois", "Place de la République", "Cimetière Lille Sud"],
            "Valenciennes": ["Local de Marly : 12 rue Salengro", "Stèle de la Bleuse Borne", "UL CGT Valenciennes 2 rue Colliez", "Place d'Armes", "Lycée Watteau", "Mont-Houy"],
            "Roubaix": ["Cimetière militaire", "Grand Place", "Gare Jean Lebas"],
            "Saint-Amand": ["Place du Mont des Bruyères"],
            "Pays de Condé": ["Mairie"]
        }
        
        self.couleurs = {
            "Lille (Violet)": "#7b2cbf", 
            "VA (Vert)": "#2d6a4f", 
            "Lille (Orange)": "#e85d04",
            "Roubaix (Bleu)": "#1d3557",
            "Bleu Clair": "#457b9d",
            "Rouge": "#e63946",
            "Jaune": "#e9c46a",
            "Gris": "#4a4e69"
        }
        
        # --- Mise en page ---
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- Panneau de saisie (Gauche) ---
        self.frame_saisie = ctk.CTkScrollableFrame(self, width=320)
        self.frame_saisie.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")

        ctk.CTkLabel(self.frame_saisie, text="PARAMÈTRES SEMAINE", font=("Arial", 16, "bold")).pack(pady=(10, 5))
        
        self.entry_date = ctk.CTkEntry(self.frame_saisie, placeholder_text="Date du Lundi (ex: 04/11)", font=("Arial", 14))
        self.entry_date.pack(pady=5, fill="x", padx=10)

        ctk.CTkLabel(self.frame_saisie, text="NOUVELLE ACTION", font=("Arial", 16, "bold")).pack(pady=(20, 5))
        
        self.combo_jour = ctk.CTkComboBox(self.frame_saisie, values=self.jours_base, font=("Arial", 14))
        self.combo_jour.pack(pady=5, fill="x", padx=10)
        
        self.combo_ville = ctk.CTkComboBox(self.frame_saisie, values=self.sections, font=("Arial", 14), command=self.maj_adresses)
        self.combo_ville.pack(pady=5, fill="x", padx=10)

        self.combo_adresse = ctk.CTkComboBox(self.frame_saisie, values=[], font=("Arial", 14))
        self.combo_adresse.pack(pady=5, fill="x", padx=10)
        self.maj_adresses(self.sections[0])

        self.entry_heure = ctk.CTkEntry(self.frame_saisie, placeholder_text="Heure (ex: 18h30)", font=("Arial", 14))
        self.entry_heure.pack(pady=5, fill="x", padx=10)

        self.entry_action = ctk.CTkEntry(self.frame_saisie, placeholder_text="Nom de l'action", font=("Arial", 14))
        self.entry_action.pack(pady=5, fill="x", padx=10)

        self.combo_couleur = ctk.CTkComboBox(self.frame_saisie, values=list(self.couleurs.keys()))
        self.combo_couleur.pack(pady=5, fill="x", padx=10)

        self.btn_photo = ctk.CTkButton(self.frame_saisie, text="Choisir Photo", command=self.choisir_image)
        self.btn_photo.pack(pady=10)
        self.chemin_photo = None

        self.btn_ajouter = ctk.CTkButton(self.frame_saisie, text="Ajouter à la liste", fg_color="green", command=self.ajouter_action)
        self.btn_ajouter.pack(pady=15)

        # --- Liste à droite ---
        self.frame_droite = ctk.CTkFrame(self)
        self.frame_droite.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")
        self.frame_droite.grid_columnconfigure(0, weight=1)
        self.frame_droite.grid_rowconfigure(0, weight=1)
        
        colonnes = ("Jour", "Heure", "Section", "Action", "Adresse")
        self.tree = ttk.Treeview(self.frame_droite, columns=colonnes, show="headings")
        for col in colonnes: 
            self.tree.heading(col, text=col)
            self.tree.column(col, width=100)
        self.tree.grid(row=0, column=0, sticky="nsew", padx=10, pady=(10, 5))

        # --- Panneau des boutons sous la liste ---
        self.frame_boutons = ctk.CTkFrame(self.frame_droite, fg_color="transparent")
        self.frame_boutons.grid(row=1, column=0, pady=10)

        self.btn_supprimer = ctk.CTkButton(self.frame_boutons, text="Supprimer sélection", fg_color="#c1121f", hover_color="#780000", command=self.supprimer_action)
        self.btn_supprimer.pack(side="left", padx=10)

        self.btn_sauvegarder = ctk.CTkButton(self.frame_boutons, text="💾 Sauvegarder Brouillon", fg_color="#023e8a", command=self.sauvegarder_projet)
        self.btn_sauvegarder.pack(side="left", padx=10)

        self.btn_charger = ctk.CTkButton(self.frame_boutons, text="📂 Charger Brouillon", fg_color="#023e8a", command=self.charger_projet)
        self.btn_charger.pack(side="left", padx=10)

        self.btn_generer = ctk.CTkButton(self, text="GÉNÉRER LE VISUEL", height=60, font=("Arial", 18, "bold"), fg_color="darkred", command=self.generer_tout)
        self.btn_generer.grid(row=1, column=0, columnspan=2, pady=20)

    def resource_path(self, relative_path):
        """ Trouve le chemin absolu vers la ressource, fonctionne pour dev et PyInstaller """
        try:
            # PyInstaller crée un dossier temporaire dans sys._MEIPASS
            base_path = sys._MEIPASS
        except Exception:
            base_path = os.path.abspath(".")
        return os.path.join(base_path, relative_path)

    # --- Sauvegarde & Chargement ---
    def sauvegarder_projet(self):
        fichier = ctk.filedialog.asksaveasfilename(defaultextension=".json", filetypes=[("Fichiers JSON", "*.json")])
        if fichier:
            with open(fichier, 'w', encoding='utf-8') as f:
                json.dump(self.actions_enregistrees, f, ensure_ascii=False, indent=4)
            messagebox.showinfo("Succès", "Planning sauvegardé avec succès !")

    def charger_projet(self):
        fichier = ctk.filedialog.askopenfilename(filetypes=[("Fichiers JSON", "*.json")])
        if fichier:
            try:
                with open(fichier, 'r', encoding='utf-8') as f:
                    self.actions_enregistrees = json.load(f)
                
                # Vider l'affichage actuel
                for item in self.tree.get_children():
                    self.tree.delete(item)
                
                # Remplir avec les données chargées
                for action in self.actions_enregistrees:
                    self.tree.insert("", "end", iid=action["id"], values=(action["jour"], action["heure_brute"], action["ville"], action["nom"], action["adresse"]))
                messagebox.showinfo("Succès", "Planning chargé !")
            except Exception as e:
                messagebox.showerror("Erreur", f"Impossible de charger le fichier :\n{e}")

    # --- Reste des fonctions ---
    def maj_adresses(self, choix_section):
        adresses = self.adresses_par_section.get(choix_section, [])
        self.combo_adresse.configure(values=adresses)
        if adresses:
            self.combo_adresse.set(adresses[0])
        else:
            self.combo_adresse.set("")

    def choisir_image(self):
        self.chemin_photo = ctk.filedialog.askopenfilename()
        if self.chemin_photo: 
            self.btn_photo.configure(text="Photo OK ✅", fg_color="green")

    def ajouter_action(self):
        if not self.chemin_photo: return
        
        action_id = str(uuid.uuid4())
        action = {
            "id": action_id,
            "jour": self.combo_jour.get(),
            "ville": self.combo_ville.get(),
            "adresse": self.combo_adresse.get(),
            "heure_brute": self.entry_heure.get(),
            "heure_tri": self.entry_heure.get().replace('h', ':').lower(),
            "nom": self.entry_action.get(),
            "couleur": self.couleurs[self.combo_couleur.get()],
            "photo": self.chemin_photo
        }
        self.actions_enregistrees.append(action)
        self.tree.insert("", "end", iid=action_id, values=(action["jour"], action["heure_brute"], action["ville"], action["nom"], action["adresse"]))
        
        self.chemin_photo = None
        self.btn_photo.configure(text="Choisir Photo", fg_color=['#3a7ebf', '#1f538d'])
        self.entry_action.delete(0, 'end') 
        self.maj_adresses(self.combo_ville.get())

    def supprimer_action(self):
        selection = self.tree.selection()
        if not selection: return
        for item_id in selection:
            self.actions_enregistrees = [a for a in self.actions_enregistrees if a['id'] != item_id]
            self.tree.delete(item_id)

    def calculer_dates_semaine(self, date_str):
        try:
            parts = date_str.split('/')
            if len(parts) == 2: date_str += f"/{datetime.now().year}"
            fmt = "%d/%m/%Y" if len(date_str.split('/')[-1]) == 4 else "%d/%m/%y"
            d_lundi = datetime.strptime(date_str, fmt)
            
            jours_affiches = []
            for i in range(7):
                d = d_lundi + timedelta(days=i)
                jours_affiches.append(f"{self.jours_base[i]} {d.day}")

            d_dimanche = d_lundi + timedelta(days=6)
            mois_lundi = self.mois_fr[d_lundi.month - 1]
            mois_dimanche = self.mois_fr[d_dimanche.month - 1]

            if mois_lundi == mois_dimanche:
                titre = f"Semaine du {d_lundi.day} au {d_dimanche.day} {mois_lundi}"
            else:
                titre = f"Semaine du {d_lundi.day} {mois_lundi} au {d_dimanche.day} {mois_dimanche}"
            return jours_affiches, titre
        except:
            return self.jours_base, "Semaine du ... au ..."

    def dessiner_fond_degrade(self, draw, largeur, hauteur):
        r1, g1, b1 = 70, 10, 15
        r2, g2, b2 = 15, 5, 5   
        for i in range(hauteur):
            r = int(r1 + (r2 - r1) * i / hauteur)
            g = int(g1 + (g2 - g1) * i / hauteur)
            b = int(b1 + (b2 - b1) * i / hauteur)
            draw.line([(0, i), (largeur, i)], fill=(r, g, b, 255))
            if i % 4 == 0:
                draw.line([(0, i), (largeur, i)], fill=(r-5, g-5, b-5, 255))

    def wrap_text(self, texte, font, max_width, draw):
        if not texte: return []
        mots = texte.split()
        lignes = []
        ligne_en_cours = ""
        for mot in mots:
            test_ligne = f"{ligne_en_cours} {mot}".strip()
            bbox = draw.textbbox((0, 0), test_ligne, font=font)
            largeur_test = bbox[2] - bbox[0]
            if largeur_test <= max_width:
                ligne_en_cours = test_ligne
            else:
                if ligne_en_cours: lignes.append(ligne_en_cours)
                ligne_en_cours = mot
        if ligne_en_cours: lignes.append(ligne_en_cours)
        return lignes

    def generer_tout(self):
        largeur_totale = 1080
        marge_gauche = 50
        marge_droite = 1030
        w_img, h_img = 230, 290 
        ecart_x = 20 
        ecart_y = 50 
        
        jours_affiches, texte_semaine = self.calculer_dates_semaine(self.entry_date.get())

        hauteur_totale = 250
        for jour_base in self.jours_base:
            actions_du_jour = [a for a in self.actions_enregistrees if a['jour'] == jour_base]
            hauteur_totale += 60 
            if actions_du_jour:
                nb_lignes = math.ceil(len(actions_du_jour) / 4)
                hauteur_totale += nb_lignes * (h_img + ecart_y)
            else:
                hauteur_totale += 20 

        planning = Image.new("RGBA", (largeur_totale, hauteur_totale))
        draw = ImageDraw.Draw(planning)
        self.dessiner_fond_degrade(draw, largeur_totale, hauteur_totale)
        
        # AJOUT MAJEUR : Utilisation de resource_path() pour Pyinstaller
        try:
            f_gros_titre = ImageFont.truetype(self.resource_path("Poppins-Bold.ttf"), 65)
            f_sous_titre = ImageFont.truetype(self.resource_path("Poppins-Regular.ttf"), 25)
            f_jour = ImageFont.truetype(self.resource_path("Poppins-Bold.ttf"), 28)
            f_bandeau = ImageFont.truetype(self.resource_path("Poppins-Bold.ttf"), 20)
            f_nom = ImageFont.truetype(self.resource_path("Poppins-Bold.ttf"), 22)
            f_adresse = ImageFont.truetype(self.resource_path("Poppins-Regular.ttf"), 16)
        except:
            print("Polices introuvables, utilisation des polices par defaut.")
            f_gros_titre = f_sous_titre = f_jour = f_bandeau = f_nom = f_adresse = ImageFont.load_default()

        draw.text((marge_gauche, 50), "PLANNING JC", fill="white", font=f_gros_titre)
        draw.text((marge_gauche, 130), texte_semaine, fill="#cccccc", font=f_sous_titre)

        y = 220
        for i, jour_base in enumerate(self.jours_base):
            jour_affiche = jours_affiches[i]
            actions_du_jour = [a for a in self.actions_enregistrees if a['jour'] == jour_base]
            actions_du_jour.sort(key=lambda x: x['heure_tri'])

            couleur_texte_jour = "white" if actions_du_jour else "#666666"
            couleur_ligne = "#888888" if actions_du_jour else "#444444"

            draw.text((marge_gauche, y), jour_affiche, fill=couleur_texte_jour, font=f_jour)
            bbox_jour = draw.textbbox((marge_gauche, y), jour_affiche, font=f_jour)
            largeur_texte_jour = bbox_jour[2] - bbox_jour[0]
            y_ligne = y + 15
            draw.line([(marge_gauche + largeur_texte_jour + 15, y_ligne), (marge_droite, y_ligne)], fill=couleur_ligne, width=1)
            
            y += 60

            if actions_du_jour:
                y_actions = y 
                for index, act in enumerate(actions_du_jour):
                    colonne = index % 4      
                    ligne = index // 4       
                    
                    x_courant = marge_gauche + colonne * (w_img + ecart_x)
                    y_courant = y_actions + ligne * (h_img + ecart_y)
                    
                    try:
                        photo = ImageOps.fit(Image.open(act["photo"]).convert("RGBA"), (w_img, h_img))
                        planning.paste(photo, (x_courant, y_courant))
                    except Exception as e:
                        messagebox.showwarning("Erreur Image", f"Impossible d'ouvrir l'image pour l'action {act['nom']}. Elle a peut-être été déplacée ou supprimée.")
                        continue
                    
                    largeur_max_texte = w_img - 24
                    lignes_nom = self.wrap_text(act["nom"], f_nom, largeur_max_texte, draw)
                    lignes_adresse = self.wrap_text(act["adresse"] if act["adresse"] else "", f_adresse, largeur_max_texte, draw)
                    
                    espace_ligne_nom = 28
                    espace_ligne_adr = 20
                    hauteur_texte_total = (len(lignes_nom) * espace_ligne_nom) + (len(lignes_adresse) * espace_ligne_adr) + 10
                    
                    hauteur_degrade = max(130, hauteur_texte_total + 30)
                    calque_sombre = Image.new('RGBA', (w_img, hauteur_degrade), (0, 0, 0, 190))
                    planning.paste(calque_sombre, (x_courant, y_courant + h_img - hauteur_degrade), calque_sombre)
                    
                    draw.rectangle([x_courant, y_courant, x_courant + w_img, y_courant + h_img], outline=act["couleur"], width=3)
                    
                    txt_bandeau = f"{act['ville']} - {act['heure_brute']}"
                    bbox_b = draw.textbbox((0, 0), txt_bandeau, font=f_bandeau)
                    w_bandeau = (bbox_b[2] - bbox_b[0]) + 16
                    h_bandeau = (bbox_b[3] - bbox_b[1]) + 10
                    draw.rectangle([x_courant, y_courant - h_bandeau//2, x_courant + w_bandeau, y_courant + h_bandeau//2], fill=act["couleur"])
                    draw.text((x_courant + 8, y_courant - h_bandeau//2 + 2), txt_bandeau, fill="white", font=f_bandeau)
                    
                    y_texte_courant = y_courant + h_img - hauteur_texte_total - 10
                    for txt in lignes_nom:
                        draw.text((x_courant + 12, y_texte_courant), txt, fill="white", font=f_nom)
                        y_texte_courant += espace_ligne_nom
                        
                    y_texte_courant += 5
                    
                    for txt in lignes_adresse:
                        draw.text((x_courant + 12, y_texte_courant), txt, fill="#dddddd", font=f_adresse)
                        y_texte_courant += espace_ligne_adr

                nb_lignes = math.ceil(len(actions_du_jour) / 4)
                y += nb_lignes * (h_img + ecart_y) + 10
            else:
                y += 15 

        out = os.path.join(os.getcwd(), "Planning_Final.png")
        planning.convert("RGB").save(out)
        os.startfile(out)

if __name__ == "__main__":
    app = HubPlanning()
    app.mainloop()