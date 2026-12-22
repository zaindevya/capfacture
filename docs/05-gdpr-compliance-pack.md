# Dossier de Conformité RGPD & Pré-Lancement Légal — TiersCheck

**Version :** 1.1  
**Date :** 22 décembre 2026  
**Objet :** Registre des activités de traitement (Art. 30 RGPD), suivi des sous-traitants, procédure de notification de violation (Art. 33–34) et liste de contrôle LCEN avant mise en ligne commerciale.

---

## 1. Registre des Activités de Traitement (Art. 30 RGPD)

| Traitement | Finalité | Base légale | Données traitées | Durée de conservation |
| :--- | :--- | :--- | :--- | :--- |
| **1. Nettoyage fichiers clients (M1/M2)** | Assainissement CSV/Excel, vérification SIRENE, préparation lots Annuaire PPF et **exports préréglés locaux (`Pennylane`, `Tiime`, `Sage/Cegid` — zéro transfert vers une PA ou un tiers)** | Exécution du service (Art. 6.1.b) | Raison sociale, SIREN/SIRET, TVA, adresse professionnelle | **24 heures maximum** (purge auto double couche + suppression 1 clic) |
| **2. Audit de factures PDF (M3/M4)** | Contrôle des mentions obligatoires 2027 et validation Factur-X 1.10 | Exécution du service (Art. 6.1.b) | Contenu du spécimen PDF (texte/image) | **24 heures maximum** (zéro rétention Vertex AI EU) |
| **3. Espace Cabinet & Marque blanche (M5)** | Authentification par lien magique, dossiers isolés, logo cabinet | Exécution du service (Art. 6.1.b) | E-mail professionnel, nom du cabinet, logo PNG/JPEG | Durée de validité du Pack Cabinet (jusqu'au 31/10/2027) ou suppression sur demande |
| **4. Facturation B2B (Stripe)** | Souscription Pass PME (49 € HT) et Pack Cabinet (299 € HT), gestion TVA | Obligation légale comptable (Art. 6.1.c) | Identité de facturation, TVA, justificatifs Stripe | **10 ans** (obligations comptables françaises, hébergé chez Stripe) |

---

## 2. Sous-traitants & Garanties (DPA)

| Sous-traitant | Rôle | Localisation | Garanties |
| :--- | :--- | :--- | :--- |
| **Scaleway SAS** | Hébergement VPS, PostgreSQL, S3 (`fr-par`) | France (Paris) | DPA signé, chiffrement au repos et en transit |
| **Google Cloud Europe** | Extraction structurée PDF via Vertex AI (`europe-west9`) | France (Paris) | Zéro rétention, zéro entraînement IA sur les documents |
| **Stripe** | Paiement en ligne et facturation B2B | UE / Clauses Contractuelles Types | PCI-DSS Niveau 1, DPA Stripe |
| **Brevo** | Envoi des liens magiques de connexion | Union Européenne | DPA Brevo, SPF/DKIM |
| **DINUM** | API publique Recherche d'Entreprises (SIRENE) | France (État) | Données publiques uniquement, cache local 30 jours |

---

## 3. Procédure en Cas de Violation de Données (Art. 33–34 RGPD)

1. **Détection & Confinement (T+0 à T+4h)** : Isoler le conteneur ou révoquer les clés compromises (`ANON_SESSION_SECRET`, `JWT_SECRET`, clés S3), purger immédiatement le bucket `tierscheck-ephemeral`.
2. **Évaluation (T+4h à T+24h)** : Déterminer la nature des données exposées (en pratique, fenêtre maximale de 24h pour les fichiers clients/PDF).
3. **Notification CNIL (<= 72h)** : Si un risque pour les droits et libertés est identifié, notifier la CNIL via le téléservice officiel sous 72 heures.
4. **Information des personnes** : En cas de risque élevé, notifier les utilisateurs Espace Cabinet concernés par e-mail sans délai.

---

## 4. Exercice des Droits RGPD (Art. 15–22)

Conformément au RGPD, les utilisateurs (dirigeants TPE/PME et collaborateurs de cabinets) disposent des droits d'accès, de rectification, d'effacement, de limitation, d'opposition et de portabilité sur leurs données personnelles :
- **Effacement immédiat en 1 clic** : suppression définitive des fichiers clients, lignes analysées et rapports PDF via `DELETE /api/v1/jobs/{id}` (purge S3 + base de données immédiate, sinon purge automatique à 24 h).
- **Contact & délai** : toute demande relative aux comptes Espace Cabinet ou à la marque blanche peut être adressée à `contact@tierscheck.fr` ; délai de réponse maximal de **1 mois**.
- **Réclamation** : droit d'introduire une réclamation auprès de la **CNIL** (`cnil.fr`).

---

## 5. Cookies & Traceurs (Directive ePrivacy / CNIL)

TiersCheck utilise **exclusivement des cookies techniques strictement nécessaires** au fonctionnement du service (session anonyme signée `anon_session_token` et authentification Espace Cabinet `HttpOnly; Secure; SameSite=Lax`). Aucun cookie publicitaire, traceur de profilage ou outil d'analyse tiers n'est déposé ; ces cookies sont **exemptés de recueil de consentement** selon les recommandations de la CNIL.

---

## 6. Liste de Contrôle Légale (LCEN) Avant Lancement Commercial

Avant l'ouverture publique en **juin 2027**, compléter obligatoirement les champs `[À COMPLÉTER AVANT MISE EN LIGNE]` dans `frontend/src/app/mentions-legales/page.tsx` :
- [ ] Raison sociale et forme juridique de l'éditeur.
- [ ] Numéro SIREN / SIRET et RCS.
- [ ] Adresse complète du siège social.
- [ ] Nom et prénom du directeur de la publication.
