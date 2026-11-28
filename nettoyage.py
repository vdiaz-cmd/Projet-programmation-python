import re

def supprimer_balises(texte):
    return re.sub(r"<[^>]+>"," ", texte)

def nettoyer_texte(texte):
    texte= supprimer_balises(texte).lower()
    texte = texte.replace("\n", " ")
    texte = re.sub(r"[^\w\s]", " ", texte) #tout sauf un lettre, chiffe,underscore ou space est remplacé
    #ponctuation!
    texte= re.sub(r"\d", " ", texte)# remplacer des chiffres
    return texte


