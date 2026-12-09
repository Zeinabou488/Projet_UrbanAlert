-- =========================================================
-- UTILISATEUR POSTGRESQL DÉDIÉ À URBANALERT
-- ---------------------------------------------------------
-- Aujourd'hui l'application se connecte avec « postgres », un
-- superutilisateur qui peut tout faire sur tout le serveur. En cas de
-- faille (injection SQL...), l'attaquant aurait ces mêmes droits.
-- Ce script crée « urbanalert », limité à la base du projet.
--
-- À lancer UNE fois, en tant que postgres, sur la base du projet :
--   psql -h localhost -U postgres -d alert -f base_de_donnees/utilisateur_dedie.sql
--
-- Le script demande ensuite le mot de passe (saisie masquée).
-- Puis, dans UrbanAlert/.env :
--   DB_USER=urbanalert
--   DB_PASSWORD=<le mot de passe choisi>
-- =========================================================

\set ON_ERROR_STOP on

BEGIN;

-- Ni superutilisateur, ni création de rôles.
-- CREATEDB uniquement pour que « python manage.py test » puisse créer
-- (puis supprimer) sa base de test.
CREATE ROLE urbanalert LOGIN NOSUPERUSER NOCREATEROLE CREATEDB;

GRANT CONNECT, TEMPORARY ON DATABASE :"DBNAME" TO urbanalert;
GRANT USAGE, CREATE ON SCHEMA public TO urbanalert;

-- Les tables existantes appartiennent à postgres : on les confie à
-- urbanalert pour que les migrations puissent les modifier.
-- (ALTER TABLE ... OWNER change aussi les séquences des clés primaires.)
DO $$
DECLARE
    t record;
BEGIN
    FOR t IN SELECT tablename FROM pg_tables WHERE schemaname = 'public' LOOP
        EXECUTE format('ALTER TABLE public.%I OWNER TO urbanalert', t.tablename);
    END LOOP;
END $$;

COMMIT;

-- Mot de passe saisi deux fois, masqué, jamais écrit dans un fichier
\password urbanalert
