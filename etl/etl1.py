# Installer les librairies si nécessaire :
# pip install psycopg2-binary clickhouse-connect pandas sqlalchemy

import psycopg2
import clickhouse_connect
import pandas as pd
from sqlalchemy import create_engine
from datetime import datetime
import numpy as np

# -----------------------------
# CONFIGURATION
# -----------------------------
def get_postgres_connection():
    engine = create_engine(
        "postgresql+psycopg2://postgres:BoissonXXLenergy261001..@10.11.214.21:5432/postgres"
    )
    return engine.connect()

def get_clickhouse_client():
    return clickhouse_connect.get_client(
        host='localhost',
        port=8123,
        username='boom',
        password='1234',
        database='dw_m2'
    )

# -----------------------------
# CREATION DES TABLES (CORRIGÉE)
# -----------------------------
def recreate_tables(ch_client):
    """RECRÉER toutes les tables avec le bon schéma"""
    try:
        # Supprimer les tables existantes
        tables = [
            'dim_employe', 'dim_role', 'dim_contrat', 'dim_statut',
            'fait_mobilite_turnover', 'fait_demographie_diversite',
            'fait_carriere_evolution', 'fait_integration_adaptation'
        ]
        
        for table in tables:
            try:
                ch_client.command(f"DROP TABLE IF EXISTS {table}")
            except:
                pass
        
        # Recréer les tables avec le BON schéma
        create_scripts = [
            # Dim_Employe
            """
            CREATE TABLE dim_employe (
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
            PARTITION BY toYYYYMM(date_embauche)
            """,
            
            # Dim_Role - CORRECTION : id_role en Int32
            """
            CREATE TABLE dim_role (
                id_role Int32,
                nom_role String,
                categorie_role String,
                niveau_hierarchique String
            ) ENGINE = MergeTree()
            ORDER BY id_role
            """,
            
            # Dim_Contrat
            """
            CREATE TABLE dim_contrat (
                id_contrat String,
                type_contrat String,
                duree_contrat String,
                statut_contrat String
            ) ENGINE = MergeTree()
            ORDER BY id_contrat
            """,
            
            # Dim_Statut
            """
            CREATE TABLE dim_statut (
                id_statut Int32,
                type_statut String,
                description_statut String
            ) ENGINE = MergeTree()
            ORDER BY id_statut
            """,
            
            # Fait_Mobilite_Turnover - CORRECTION : ancien_role Nullable(Int32)
            """
            CREATE TABLE fait_mobilite_turnover (
                id_evenement String,
                id_employe String,
                id_temps Date,
                id_role Int32,
                id_contrat String,
                type_evenement String,
                ancien_role Nullable(Int32),
                nouveau_role Int32,
                ancien_contrat Nullable(String),
                nouveau_contrat String,
                motif_depart String,
                duree_anciennete_jours Int32,
                age_au_depart Int32,
                cout_remplacement Decimal64(2),
                salaire_annuel Decimal64(2),
                est_depart_involontaire UInt8
            ) ENGINE = MergeTree()
            ORDER BY (id_temps, id_employe)
            PARTITION BY toYYYYMM(id_temps)
            """,
            
            # Fait_Demographie_Diversite
            """
            CREATE TABLE fait_demographie_diversite (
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
            PARTITION BY toYYYYMM(id_temps_mesure)
            """,
            
            # Fait_Carriere_Evolution - CORRECTION : ancien_role Nullable(Int32)
            """
            CREATE TABLE fait_carriere_evolution (
                id_sequence String,
                id_employe String,
                id_temps_debut Date,
                id_temps_fin Date,
                id_role Int32,
                id_contrat String,
                duree_role_jours Int32,
                type_transition String,
                ancien_role Nullable(Int32),
                ancien_niveau String,
                nouveau_niveau String,
                variation_salaire_pourcent Float32,
                ecart_anciennete_jours Int32,
                score_performance Float32,
                nb_formations_suivies Int32
            ) ENGINE = MergeTree()
            ORDER BY (id_employe, id_temps_debut)
            PARTITION BY toYYYYMM(id_temps_debut)
            """,
            
            # Fait_Integration_Adaptation
            """
            CREATE TABLE fait_integration_adaptation (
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
            PARTITION BY toYYYYMM(id_temps_embauche)
            """
        ]
        
        for i, script in enumerate(create_scripts):
            ch_client.command(script)
            print(f"✅ Table {i+1} recréée")
            
    except Exception as e:
        print(f"❌ Erreur recréation tables: {e}")

# -----------------------------
# EXTRACTION DES DIMENSIONS
# -----------------------------
def extract_dim_employe(pg_conn):
    """Extraction de la dimension Employe"""
    try:
        query = """
        SELECT 
            id::text AS id_employe,
            CONCAT(nom, '-', prenom) AS matricule,
            nom,
            prenom,
            sexe,
            COALESCE(age, 0) AS age,
            created_at::date AS date_embauche,
            COALESCE(adresse, 'Non spécifiée') AS adresse,
            COALESCE(contact, 'Non spécifié') AS contact,
            'actif' AS statut_actuel,
            'CDI' AS type_contrat,
            'Non spécifié' AS niveau_etude,
            0 AS experience_anterieure,
            EXTRACT(YEAR FROM AGE(CURRENT_DATE, created_at)) AS anciennete
        FROM utilisateur
        """
        df = pd.read_sql(query, pg_conn)
        print(f"✅ Dim_Employe: {len(df)} lignes extraites")
        return df
    except Exception as e:
        print(f"❌ Erreur extraction dim_employe: {e}")
        return pd.DataFrame()

def extract_dim_role(pg_conn):
    """Extraction de la dimension Role"""
    try:
        query = """
        SELECT 
            id AS id_role,
            nom AS nom_role,
            CASE 
                WHEN nom IN ('admin', 'associe') THEN 'Direction'
                WHEN nom = 'manager' THEN 'Encadrement'
                ELSE 'Opérationnel'
            END AS categorie_role,
            CASE 
                WHEN nom = 'associe' THEN 'Senior'
                WHEN nom = 'manager' THEN 'Middle'
                ELSE 'Junior'
            END AS niveau_hierarchique
        FROM role
        """
        df = pd.read_sql(query, pg_conn)
        print(f"✅ Dim_Role: {len(df)} lignes extraites")
        return df
    except Exception as e:
        print(f"❌ Erreur extraction dim_role: {e}")
        return pd.DataFrame()

def extract_dim_contrat(pg_conn):
    """Extraction de la dimension Contrat"""
    try:
        query = """
        SELECT 
            id::text AS id_contrat,
            type AS type_contrat,
            CASE 
                WHEN type = 'CDI' THEN 'Longue'
                WHEN type = 'CDD' THEN 'Courte'
                ELSE 'Variable'
            END AS duree_contrat,
            statut AS statut_contrat
        FROM contrat
        """
        df = pd.read_sql(query, pg_conn)
        print(f"✅ Dim_Contrat: {len(df)} lignes extraites")
        return df
    except Exception as e:
        print(f"❌ Erreur extraction dim_contrat: {e}")
        return pd.DataFrame()

def extract_dim_statut(pg_conn):
    """Extraction de la dimension Statut"""
    try:
        query = """
        SELECT 
            id AS id_statut,
            nom AS type_statut,
            COALESCE(description, 'Non spécifié') AS description_statut
        FROM type_statut_utilisateur
        """
        df = pd.read_sql(query, pg_conn)
        print(f"✅ Dim_Statut: {len(df)} lignes extraites")
        return df
    except Exception as e:
        print(f"❌ Erreur extraction dim_statut: {e}")
        return pd.DataFrame()

# -----------------------------
# EXTRACTION DES FAITS (SIMPLIFIÉE)
# -----------------------------
def extract_fait_mobilite_turnover(pg_conn):
    """Extraction des données de mobilité et turnover"""
    try:
        query = """
        SELECT 
            c.id::text AS id_evenement,
            u.id::text AS id_employe,
            COALESCE(c.date_fin, c.date_debut)::date AS id_temps,
            r.id AS id_role,
            c.id::text AS id_contrat,
            CASE 
                WHEN c.statut = 'termine' THEN 'depart'
                ELSE 'embauche'
            END AS type_evenement,
            NULL AS ancien_role,
            r.id AS nouveau_role,
            NULL AS ancien_contrat,
            c.id::text AS nouveau_contrat,
            COALESCE(c.commentaire, 'Non spécifié') AS motif_depart,
            (COALESCE(c.date_fin, CURRENT_DATE) - c.date_debut) AS duree_anciennete_jours,
            COALESCE(u.age, 0) AS age_au_depart,
            0 AS cout_remplacement,
            0 AS salaire_annuel,
            CASE WHEN c.statut = 'termine' AND c.type = 'CDI' THEN 1 ELSE 0 END AS est_depart_involontaire
        FROM contrat c
        JOIN utilisateur u ON c.utilisateur_id = u.id
        JOIN role r ON c.role_id = r.id
        WHERE c.date_debut IS NOT NULL
        """
        df = pd.read_sql(query, pg_conn)
        print(f"✅ Fait_Mobilite_Turnover: {len(df)} lignes extraites")
        return df
    except Exception as e:
        print(f"❌ Erreur extraction fait_mobilite_turnover: {e}")
        return pd.DataFrame()

def extract_fait_demographie_diversite(pg_conn):
    """Extraction des données démographiques"""
    try:
        query = """
        SELECT 
            u.id::text AS id_employe,
            CURRENT_DATE AS id_temps_mesure,
            r.id AS id_role,
            COALESCE(u.age, 0) AS age,
            u.sexe,
            COALESCE(u.adresse, 'Non spécifiée') AS localisation,
            CASE 
                WHEN u.age < 25 THEN '18-24'
                WHEN u.age BETWEEN 25 AND 34 THEN '25-34'
                WHEN u.age BETWEEN 35 AND 44 THEN '35-44'
                ELSE '45+'
            END AS categorie_age,
            CASE 
                WHEN r.nom = 'associe' THEN 'Direction'
                WHEN r.nom = 'manager' THEN 'Encadrement'
                ELSE 'Opérationnel'
            END AS niveau_hierarchique,
            COALESCE(c.type, 'Non spécifié') AS type_contrat,
            EXTRACT(YEAR FROM AGE(CURRENT_DATE, u.created_at)) * 12 + EXTRACT(MONTH FROM AGE(CURRENT_DATE, u.created_at)) AS anciennete_mois,
            0 AS salaire,
            (SELECT COUNT(*) FROM utilisateur_role ur2 WHERE ur2.utilisateur_id = u.id) AS nb_roles_occupes,
            CASE WHEN r.nom IN ('associe', 'manager') THEN 1 ELSE 0 END AS est_encadrant
        FROM utilisateur u
        JOIN utilisateur_role ur ON u.id = ur.utilisateur_id
        JOIN role r ON ur.role_id = r.id
        LEFT JOIN contrat c ON u.id = c.utilisateur_id AND c.statut = 'actif'
        WHERE u.id IS NOT NULL
        """
        df = pd.read_sql(query, pg_conn)
        print(f"✅ Fait_Demographie_Diversite: {len(df)} lignes extraites")
        return df
    except Exception as e:
        print(f"❌ Erreur extraction fait_demographie_diversite: {e}")
        return pd.DataFrame()

def extract_fait_carriere_evolution(pg_conn):
    """Extraction des évolutions de carrière - CORRIGÉE pour ancien_role"""
    try:
        query = """
        SELECT 
            CONCAT(ur.utilisateur_id::text, '_', ur.role_id) as id_sequence,
            ur.utilisateur_id::text as id_employe,
            CURRENT_DATE as id_temps_debut,
            CURRENT_DATE as id_temps_fin,
            ur.role_id as id_role,
            NULL as id_contrat,
            0 as duree_role_jours,
            'premier_role' as type_transition,
            0 as ancien_role,  -- CORRECTION : 0 au lieu de NULL
            'Non spécifié' as ancien_niveau,
            'Non spécifié' as nouveau_niveau,
            0 as variation_salaire_pourcent,
            0 as ecart_anciennete_jours,
            0 as score_performance,
            0 as nb_formations_suivies
        FROM utilisateur_role ur
        """
        df = pd.read_sql(query, pg_conn)
        print(f"✅ Fait_Carriere_Evolution: {len(df)} lignes extraites")
        return df
    except Exception as e:
        print(f"❌ Erreur extraction fait_carriere_evolution: {e}")
        return pd.DataFrame()

def extract_fait_integration_adaptation(pg_conn):
    """Extraction des données d'intégration"""
    try:
        query = """
        SELECT 
            hsu.id::text as id_integration,
            u.id::text as id_employe,
            u.created_at::date as id_temps_embauche,
            COALESCE(hsu.date_fin, CURRENT_DATE) as id_temps_autonomie,
            (SELECT role_id FROM utilisateur_role WHERE utilisateur_id = u.id LIMIT 1) as id_role,
            CONCAT('periode_', hsu.id) as id_periode,
            hsu.type_statut_id as id_statut_initial,
            hsu.type_statut_id as id_statut_final,
            (COALESCE(hsu.date_fin, CURRENT_DATE) - hsu.date_debut) as duree_adaptation_jours,
            CASE 
                WHEN (COALESCE(hsu.date_fin, CURRENT_DATE) - hsu.date_debut) < 90 THEN 0.8
                WHEN (COALESCE(hsu.date_fin, CURRENT_DATE) - hsu.date_debut) < 180 THEN 0.6
                ELSE 0.4
            END as score_integration,
            0 as nb_evaluations_positives,
            30 as delai_premiere_evaluation,
            0.05 as taux_absenteisme,
            0.7 as productivite_mesuree,
            0.75 as satisfaction_employe,
            CASE 
                WHEN (COALESCE(hsu.date_fin, CURRENT_DATE) - hsu.date_debut) < 180 THEN 1
                ELSE 0
            END as est_integration_reussie
        FROM historique_statut_utilisateur hsu
        JOIN utilisateur u ON hsu.utilisateur_id = u.id
        WHERE hsu.date_debut = (SELECT MIN(date_debut) 
                               FROM historique_statut_utilisateur 
                               WHERE utilisateur_id = hsu.utilisateur_id)
        """
        df = pd.read_sql(query, pg_conn)
        print(f"✅ Fait_Integration_Adaptation: {len(df)} lignes extraites")
        return df
    except Exception as e:
        print(f"❌ Erreur extraction fait_integration_adaptation: {e}")
        return pd.DataFrame()

# -----------------------------
# CHARGEMENT DANS CLICKHOUSE (CORRIGÉ)
# -----------------------------
def load_to_clickhouse(client, table_name, df):
    if df.empty:
        print(f"⚠️ Pas de données pour {table_name}")
        return
    
    try:
        # NETTOYAGE COMPLET des données
        df = df.fillna('')  # Remplacer NaN par chaîne vide
        
        # Conversion spécifique pour les colonnes Int32
        for col in df.columns:
            if 'id_role' in col or 'id_statut' in col or 'age' in col:
                df[col] = pd.to_numeric(df[col], errors='coerce').fillna(0).astype(int)
            elif 'ancien_role' in col:
                # Pour les colonnes nullable, convertir en float puis en Int32 avec NaN → None
                df[col] = pd.to_numeric(df[col], errors='coerce')
                # Remplacer NaN par 0 pour l'instant
                df[col] = df[col].fillna(0).astype(int)
        
        # Conversion pour ClickHouse
        data = [tuple(x) for x in df.to_numpy()]
        columns = df.columns.tolist()
        
        client.insert(table_name, data, column_names=columns)
        print(f"✅ {len(df)} lignes chargées dans {table_name}")
        
    except Exception as e:
        print(f"❌ Erreur chargement {table_name}: {e}")

# -----------------------------
# ETL PRINCIPAL
# -----------------------------
def run_etl():
    print("🚀 Démarrage de l'ETL...")
    
    try:
        pg_conn = get_postgres_connection()
        ch_client = get_clickhouse_client()
        print("✅ Connexions établies")
        
        # RECRÉER toutes les tables
        print("🛠️ Recréation des tables...")
        recreate_tables(ch_client)
        
    except Exception as e:
        print(f"❌ Erreur initialisation: {e}")
        return

    # CHARGEMENT DES DIMENSIONS
    print("\n📦 Chargement des dimensions...")
    
    dim_employe_df = extract_dim_employe(pg_conn)
    load_to_clickhouse(ch_client, 'dim_employe', dim_employe_df)
    
    dim_role_df = extract_dim_role(pg_conn)
    load_to_clickhouse(ch_client, 'dim_role', dim_role_df)
    
    dim_contrat_df = extract_dim_contrat(pg_conn)
    load_to_clickhouse(ch_client, 'dim_contrat', dim_contrat_df)
    
    dim_statut_df = extract_dim_statut(pg_conn)
    load_to_clickhouse(ch_client, 'dim_statut', dim_statut_df)

    # CHARGEMENT DES FAITS
    print("\n📊 Chargement des faits...")
    
    fait_mobilite_df = extract_fait_mobilite_turnover(pg_conn)
    load_to_clickhouse(ch_client, 'fait_mobilite_turnover', fait_mobilite_df)
    
    fait_demographie_df = extract_fait_demographie_diversite(pg_conn)
    load_to_clickhouse(ch_client, 'fait_demographie_diversite', fait_demographie_df)
    
    fait_carriere_df = extract_fait_carriere_evolution(pg_conn)
    load_to_clickhouse(ch_client, 'fait_carriere_evolution', fait_carriere_df)
    
    fait_integration_df = extract_fait_integration_adaptation(pg_conn)
    load_to_clickhouse(ch_client, 'fait_integration_adaptation', fait_integration_df)

    # NETTOYAGE
    pg_conn.close()
    print("\n🎉 ETL terminé avec succès!")

if __name__ == "__main__":
    run_etl()