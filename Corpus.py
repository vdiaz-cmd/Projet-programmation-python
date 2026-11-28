import os
from pathlib import Path
import pandas as pd
import re
from Document import Document
from Author import Author
from nettoyage import nettoyer_texte


def supprimer_balises(texte):
    return re.sub(r"<[^>]+>"," ", texte)

class Corpus:

    _instance = None
    
    @classmethod
    def get_instance(cls, nom="corpus"):
        if cls._instance is None:
            cls._instance = cls(nom)
        return cls._instance


    def __init__(self, nom):
        self.nom = nom
        self.authors = {}  # clé : nom de l'auteur, valeur : objet Author
        self.id2doc = {}   # clé : doc_id, valeur : objet Document
        self.ndoc = 0
        self.naut = 0
        self._chaine = None
 
    def add(self, doc):
        doc_id = self.ndoc
        self.id2doc[doc_id] = doc
        self.ndoc += 1

        if doc.auteur not in self.authors:
            self.authors[doc.auteur] = Author(doc.auteur)
            self.naut += 1
        self.authors[doc.auteur].add(doc_id, doc)
        self._chaine = None #le corpus a changé donc il faut reconstruire la chaÎne

    def afficher_par_date(self, n=5):
        docs = sorted(self.id2doc.values(), key=lambda d: d.date)
        for doc in docs[:n]:
            print(f"{doc.date} - {doc}")

    def afficher_par_titre(self, n=5):
        docs = sorted(self.id2doc.values(), key=lambda d: d.titre.lower())
        for doc in docs[:n]:
            print(f"{doc} ({doc.date})")

    def __repr__(self):
        return f"Corpus '{self.nom}' : {self.ndoc} document(s), {self.naut} auteur(s)"

    def save(self):
        lignes = [{"id": doc_id, **doc.to_dict()} for doc_id, doc in self.id2doc.items()]
        df = pd.DataFrame(lignes)
        df.to_csv(f"{self.nom}.csv", sep="\t", index=False)

    def load(path):
        nom = Path(path).stem
        corpus = Corpus(nom)
        if os.path.exists(path):
            df = pd.read_csv(path, sep="\t", keep_default_na=False)
            for ligne in df.to_dict("records"):
                ligne.pop("id")
                ligne.pop("type")# À VOIR 
                corpus.add(Document(**ligne))
        return corpus

    def _getchaine(self):
        #une seule fois au moment du premier appel.
        if self._chaine is None:
            self._chaine = " ".join(doc.texte for doc in self.id2doc.values()) #avec ça on va construire cette chaˆıne
        return self._chaine
    def search(self, mot, contexte=30):
        chaine = self._getchaine()
        resultats = []
        for m in re.finditer(re.escape(mot), chaine, re.IGNORECASE): #re.escape protège les caractères spéciaux : si on cherche C++ ou a.b,
            #ils sont pris littéralement
            debut = max(0, m.start() - contexte) #les caracteres avant le mot, max fait que il n'y a pas de nombre négatives
            resultats.append(chaine[debut:m.end() + contexte]) #les caracteres après le mot
        return resultats

    def concorde(self, motif, contexte=30):     
        chaine = self._getchaine()
        lignes = []
        for m in re.finditer(re.escape(motif), chaine, re.IGNORECASE):
            lignes.append({
                "contexte gauche": chaine[max(0, m.start() - contexte): m.start()],
                "motif trouvé": m.group(),
                "contexte droit": chaine[m.end(): m.end() + contexte],
            })
        return pd.DataFrame(lignes, columns=["contexte gauche", "motif trouvé", "contexte droit"])



    def dictionary_words(self):
        chaine = self._getchaine()
        chaine_propre = nettoyer_texte(chaine)
        words = set()

        words.update(re.split(r"[\n | \s | \t]",chaine_propre))
        words.discard("")

        vocabulaire = {}
        i = 0
        for word in words:
            vocabulaire[i] = word
            i = i + 1

        return vocabulaire

    def dictionary_words_term_freq(self):
        words = re.split(r"[\n | \s | \t]",nettoyer_texte(self._getchaine()))
        words = [word for word in words if word.strip()]
        freq = pd.Series(words).value_counts().reset_index()

        freq.columns = ["word","freq"]
        return freq

    def dictionary_words_doc_freq(self):
        wordlist = []
        for id, doc in self.id2doc.items():
            words = re.split(r"[\n | \s | \t]",nettoyer_texte(doc.texte))
            words = [word for word in words if word.strip()]

            for word in words: 
                wordlist.append((id,word))
        df = pd.DataFrame(wordlist,columns=['id','word'])
        freq_doc = df.groupby("word")["id"].nunique().reset_index(name = "freq")
        return freq_doc










