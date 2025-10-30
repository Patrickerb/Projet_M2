-- ============================================================
-- 📦 Création du schéma Data Warehouse RH (ClickHouse)
-- ============================================================
CREATE DATABASE IF NOT EXISTS dw_rh;
USE dw_rh;

-- ============================================================
-- 🧩 DIMENSIONS PRINCIPALES
-- ============================================================

-- ---------- 1️⃣ Dim_Employe ----------
CREATE TABLE IF NOT EXISTS dim_employe (
    id_employe String,
    matricule String,
    nom String,
    prenom String,
    sexe String,
    age Int32,
    date_embauche Date,
    adresse String,
    contact String,
    statut_actuel String,
    type_contrat String,
    niveau_etude String,
    experience_anterieure Int32,
    anciennete Float64
) ENGINE = MergeTree()
ORDER BY (id_employe, date_embauche)
PARTITION BY toYYYYMM(date_embauche);

-- ---------- 2️⃣ Dim_Role ----------
CREATE TABLE IF NOT EXISTS dim_role (
    id_role Int32,
    nom_role String,
    categorie_role String,
    niveau_hierarchique String
) ENGINE = MergeTree()
ORDER BY id_role;

-- ---------- 3️⃣ Dim_Contrat ----------
CREATE TABLE IF NOT EXISTS dim_contrat (
    id_contrat String,
    type_contrat String,
    duree_contrat String,
    statut_contrat String
) ENGINE = MergeTree()
ORDER BY id_contrat;

-- ---------- 4️⃣ Dim_Statut ----------
CREATE TABLE IF NOT EXISTS dim_statut (
    id_statut Int32,
    type_statut String,
    description_statut String
) ENGINE = MergeTree()
ORDER BY id_statut;

-- ---------- 5️⃣ Dim_Temps ----------
CREATE TABLE IF NOT EXISTS dim_temps (
    id_temps Date,
    jour Int32,
    mois Int32,
    trimestre Int32,
    annee Int32,
    jour_semaine String,
    est_weekend UInt8,
    est_ferie UInt8
) ENGINE = MergeTree()
ORDER BY id_temps;

-- ---------- 6️⃣ Dim_Periode_Adaptation ----------
CREATE TABLE IF NOT EXISTS dim_periode_adaptation (
    id_periode String,
    duree_jours Int32,
    categorie_duree String,
    niveau_difficulte String
) ENGINE = MergeTree()
ORDER BY id_periode;

-- ============================================================
-- 📊 TABLES DE FAITS SPÉCIALISÉES - VERSION CLICKHOUSE
-- ============================================================

-- ---------- FAIT 1️⃣ : Fait_Mobilite_Turnover ----------
CREATE TABLE IF NOT EXISTS fait_mobilite_turnover (
    id_evenement String,
    id_employe String,
    id_temps Date,
    id_role Int32,
    id_contrat String,
    type_evenement String,
    ancien_role Int32,
    nouveau_role Int32,
    ancien_contrat String,
    nouveau_contrat String,
    motif_depart String,
    duree_anciennete_jours Int32,
    age_au_depart Int32,
    cout_remplacement Decimal64(2),
    salaire_annuel Decimal64(2),
    est_depart_involontaire UInt8
) ENGINE = MergeTree()
ORDER BY (id_temps, id_employe)
PARTITION BY toYYYYMM(id_temps);

-- ---------- FAIT 2️⃣ : Fait_Demographie_Diversite ----------
CREATE TABLE IF NOT EXISTS fait_demographie_diversite (
    id_employe String,
    id_temps_mesure Date,
    id_role Int32,
    age Int32,
    sexe String,
    localisation String,
    categorie_age String,
    niveau_hierarchique String,
    type_contrat String,
    anciennete_mois Int32,
    salaire Decimal64(2),
    nb_roles_occupes Int32,
    est_encadrant UInt8
) ENGINE = MergeTree()
ORDER BY (id_temps_mesure, id_role)
PARTITION BY toYYYYMM(id_temps_mesure);

-- ---------- FAIT 3️⃣ : Fait_Carriere_Evolution ----------
CREATE TABLE IF NOT EXISTS fait_carriere_evolution (
    id_sequence String,
    id_employe String,
    id_temps_debut Date,
    id_temps_fin Date,
    id_role Int32,
    id_contrat String,
    duree_role_jours Int32,
    type_transition String,
    ancien_role Int32,
    ancien_niveau String,
    nouveau_niveau String,
    variation_salaire_pourcent Float32,
    ecart_anciennete_jours Int32,
    score_performance Float32,
    nb_formations_suivies Int32
) ENGINE = MergeTree()
ORDER BY (id_employe, id_temps_debut)
PARTITION BY toYYYYMM(id_temps_debut);

-- ---------- FAIT 4️⃣ : Fait_Integration_Adaptation ----------
CREATE TABLE IF NOT EXISTS fait_integration_adaptation (
    id_integration String,
    id_employe String,
    id_temps_embauche Date,
    id_temps_autonomie Date,
    id_role Int32,
    id_periode String,
    id_statut_initial Int32,
    id_statut_final Int32,
    duree_adaptation_jours Int32,
    score_integration Float32,
    nb_evaluations_positives Int32,
    delai_premiere_evaluation Int32,
    taux_absenteisme Float32,
    productivite_mesuree Float32,
    satisfaction_employe Float32,
    est_integration_reussie UInt8
) ENGINE = MergeTree()
ORDER BY (id_temps_embauche, id_role)
PARTITION BY toYYYYMM(id_temps_embauche);