import numpy as np
import pandas as pd
from nettoyage import nettoyer_texte
from scipy.sparse import csr_matrix
from scipy.sparse.linalg import norm
from tqdm import tqdm

class SearchEngine:
    def __init__(self, corpus):
        self.corpus= corpus
        self.docs= list(corpus.id2doc.values())
        self.n_docs = len(self.docs)
        
        mots = set() #évite les doublons
        for doc in self.docs:
            mots.update(m for m in nettoyer_texte(doc.texte).split())
        self.vocab = {mot: {"id": i, "tf_total": 0, "df": 0}
            for i, mot in enumerate(sorted(mots))}


        lignes=[]
        colonnes=[]
        valeurs=[]

        for i, doc in enumerate(
            tqdm(self.docs, desc="Construction de la matrice TF", unit="doc")
        ):
            compteur={}
            for mot in [m for m in nettoyer_texte(doc.texte).split()]:
                compteur[mot]= compteur.get(mot,0) +1
            for mot,c in compteur.items():
                lignes.append(i)
                colonnes.append(self.vocab[mot]["id"]) # id sert pour savoir la colonne où est le mot
                valeurs.append(c)
        self.mat_TF = csr_matrix((valeurs, (lignes, colonnes)),
                             shape=(self.n_docs, len(self.vocab)), #dimensions
                                 dtype=float)



        tf_total = self.mat_TF.sum(axis=0).A1 #A1 renvoie le contenu de la matrice sous forme de tableau 1-D
        df = self.mat_TF.getnnz(axis=0) #get number of non-zeros
        for mot, info in self.vocab.items():
            info["tf_total"] = int(tf_total[info["id"]])
            info["df"] = int(df[info["id"]])

        

                
        self.idf = np.log(self.n_docs / df)
        self.mat_TFxIDF = csr_matrix(self.mat_TF.multiply(self.idf))


        self.normes_tf = norm(self.mat_TF, axis=1)
        self.normes_tfidf = norm(self.mat_TFxIDF, axis=1)

        
    def search(self, requete, n=5, tfidf=True):

        # on choisit la matrice et les normes (TF ou TFxIDF)
        mat = self.mat_TFxIDF if tfidf else self.mat_TF
        normes = self.normes_tfidf if tfidf else self.normes_tf

        # Étape 2 : transformer les mots-clefs en vecteur sur le vocabulaire
        q = np.zeros(len(self.vocab)) #positions tableau 0
        for mot in nettoyer_texte(requete).split():
            if mot in self.vocab:  #ignore des mots inconnus                 
                q[self.vocab[mot]["id"]] += 1 # pour avoir la position et mot avec le valeur
        if q.sum() == 0:  # aucun mot connu ou dans le vocab
            return pd.DataFrame(columns=["score", "titre", "auteur", "date", "url"]) #return un data frame vide
        if tfidf:
            q = q * self.idf # pour voir ce qui a d'importance et ce qui non

        # Étape 3 : similarité cosinus
        produits = mat.dot(q) # produit scalaire avec chaque document
        denominateur = normes * np.linalg.norm(q)
        scores = np.divide(produits, denominateur,
                           out=np.zeros_like(produits), where=denominateur > 0) # where évite la division par 0 

        # Étape 4 : trier du meilleur au moins bon, garder les n premiers 
        meilleurs = np.argsort(scores)[::-1][:n] 
        meilleurs = [i for i in meilleurs if scores[i] > 0]#si il n'est pas plus grande que 0, on ne le prend pas en compte

        lignes = []
        for i in meilleurs:
            doc = self.docs[i]
            lignes.append({"score": round(float(scores[i]), 4),
                           "titre": doc.titre,
                           "auteur": doc.auteur,
                           "date": doc.date,
                           "url": doc.url})
        return pd.DataFrame(lignes, columns=["score", "titre", "auteur", "date", "url"])   


        



        




