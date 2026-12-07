--
-- PostgreSQL database dump
--

\restrict WlymPoi9ZNWa9ZxStkaKJ6ulU0adITabKEvSLfceSHtljS10YLy4sbJzsl1hEsV

-- Dumped from database version 17.10
-- Dumped by pg_dump version 17.10

SET statement_timeout = 0;
SET lock_timeout = 0;
SET idle_in_transaction_session_timeout = 0;
SET transaction_timeout = 0;
SET client_encoding = 'UTF8';
SET standard_conforming_strings = on;
SELECT pg_catalog.set_config('search_path', '', false);
SET check_function_bodies = false;
SET xmloption = content;
SET client_min_messages = warning;
SET row_security = off;

SET default_tablespace = '';

SET default_table_access_method = heap;

--
-- Name: alembic_version; Type: TABLE; Schema: public; Owner: mikrotik_manager
--

CREATE TABLE public.alembic_version (
    version_num character varying(32) NOT NULL
);


ALTER TABLE public.alembic_version OWNER TO mikrotik_manager;

--
-- Name: permissions; Type: TABLE; Schema: public; Owner: mikrotik_manager
--

CREATE TABLE public.permissions (
    id uuid NOT NULL,
    code character varying(100) NOT NULL,
    description character varying(255) DEFAULT ''::character varying NOT NULL
);


ALTER TABLE public.permissions OWNER TO mikrotik_manager;

--
-- Name: role_permissions; Type: TABLE; Schema: public; Owner: mikrotik_manager
--

CREATE TABLE public.role_permissions (
    role_id uuid NOT NULL,
    permission_id uuid NOT NULL
);


ALTER TABLE public.role_permissions OWNER TO mikrotik_manager;

--
-- Name: roles; Type: TABLE; Schema: public; Owner: mikrotik_manager
--

CREATE TABLE public.roles (
    id uuid NOT NULL,
    name character varying(64) NOT NULL,
    description character varying(255) DEFAULT ''::character varying NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL
);


ALTER TABLE public.roles OWNER TO mikrotik_manager;

--
-- Name: user_roles; Type: TABLE; Schema: public; Owner: mikrotik_manager
--

CREATE TABLE public.user_roles (
    user_id uuid NOT NULL,
    role_id uuid NOT NULL
);


ALTER TABLE public.user_roles OWNER TO mikrotik_manager;

--
-- Name: user_sessions; Type: TABLE; Schema: public; Owner: mikrotik_manager
--

CREATE TABLE public.user_sessions (
    id uuid NOT NULL,
    user_id uuid NOT NULL,
    session_token_hash character varying(64) NOT NULL,
    csrf_token_hash character varying(64) NOT NULL,
    expires_at timestamp with time zone NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    last_activity_at timestamp with time zone DEFAULT now() NOT NULL,
    revoked_at timestamp with time zone
);


ALTER TABLE public.user_sessions OWNER TO mikrotik_manager;

--
-- Name: users; Type: TABLE; Schema: public; Owner: mikrotik_manager
--

CREATE TABLE public.users (
    id uuid NOT NULL,
    username character varying(64) NOT NULL,
    display_name character varying(128) NOT NULL,
    password_hash character varying(255) NOT NULL,
    is_active boolean DEFAULT true NOT NULL,
    created_at timestamp with time zone DEFAULT now() NOT NULL,
    updated_at timestamp with time zone DEFAULT now() NOT NULL,
    last_login_at timestamp with time zone
);


ALTER TABLE public.users OWNER TO mikrotik_manager;

--
-- Data for Name: alembic_version; Type: TABLE DATA; Schema: public; Owner: mikrotik_manager
--

COPY public.alembic_version (version_num) FROM stdin;
0001_identity
\.


--
-- Data for Name: permissions; Type: TABLE DATA; Schema: public; Owner: mikrotik_manager
--

COPY public.permissions (id, code, description) FROM stdin;
105952e2-e447-4b26-b6b0-ac7f403897c8	users.read	Consulter les utilisateurs
946820d8-8820-4753-878c-aae47f988e9f	users.manage	Créer et gérer les utilisateurs
e7e260ed-b665-4029-9317-3efc148fb3e0	roles.read	Consulter les rôles
0359f49c-d93a-40ad-a3bf-d4d8cc09a7fe	permissions.read	Consulter le catalogue des permissions
37c38e50-a57c-4179-89cd-563feea74c87	sessions.manage	Révoquer les sessions d'autres utilisateurs
ba927f88-35d3-4e52-87ef-54f51dfd49fc	dashboard.read	Consulter le tableau de bord
0289f99c-b7e1-4a30-aa1b-cb9ee7267e31	routers.read	Consulter les routeurs
0d3e1da6-c864-4b3a-9611-6e946222ade9	routers.manage	Gérer les routeurs
6577048b-0306-4eb6-a610-9a61e35e8ac5	router.config.read	Consulter la configuration des routeurs
46c90987-649a-4dc2-accb-36ddb65dcaa2	router.config.write	Modifier la configuration des routeurs
8c0ab4f7-563d-469c-a35b-f334ece2bde4	diagnostics.run	Exécuter les diagnostics
0ce14efb-40a0-4182-9ffd-31ec528163d1	monitoring.read	Consulter le monitoring
418eee3f-cf93-4426-9e73-3dc8e3171d93	backup.create	Créer une sauvegarde
5324a0c6-9b44-4559-8afe-1b15233ea73d	backup.download	Télécharger une sauvegarde
0be162a5-786e-4980-84de-3c189a866bc8	backup.restore	Restaurer une sauvegarde
8908e4fd-9eaf-437a-8b88-e68fa8ed5d1f	audit.read	Consulter les événements d'audit
6b112d57-7d47-44aa-8443-1abdbfcf21be	settings.read	Consulter les paramètres
5267b07d-758f-498e-b420-ac4a24eedcb8	settings.manage	Gérer les paramètres
7db79df3-7322-4391-aaf9-8db7fd08c975	roles.manage	Attribuer ou modifier les rôles système
\.


--
-- Data for Name: role_permissions; Type: TABLE DATA; Schema: public; Owner: mikrotik_manager
--

COPY public.role_permissions (role_id, permission_id) FROM stdin;
65774de5-08f9-46e3-87d6-2f9032507ce0	0d3e1da6-c864-4b3a-9611-6e946222ade9
be1cbaeb-8fd7-4803-bd4f-a8b2b2907a29	0d3e1da6-c864-4b3a-9611-6e946222ade9
65774de5-08f9-46e3-87d6-2f9032507ce0	6b112d57-7d47-44aa-8443-1abdbfcf21be
65774de5-08f9-46e3-87d6-2f9032507ce0	46c90987-649a-4dc2-accb-36ddb65dcaa2
be1cbaeb-8fd7-4803-bd4f-a8b2b2907a29	46c90987-649a-4dc2-accb-36ddb65dcaa2
65774de5-08f9-46e3-87d6-2f9032507ce0	0be162a5-786e-4980-84de-3c189a866bc8
65774de5-08f9-46e3-87d6-2f9032507ce0	ba927f88-35d3-4e52-87ef-54f51dfd49fc
be1cbaeb-8fd7-4803-bd4f-a8b2b2907a29	ba927f88-35d3-4e52-87ef-54f51dfd49fc
63774b67-00a6-411a-b099-22fa7ed90810	ba927f88-35d3-4e52-87ef-54f51dfd49fc
65774de5-08f9-46e3-87d6-2f9032507ce0	105952e2-e447-4b26-b6b0-ac7f403897c8
65774de5-08f9-46e3-87d6-2f9032507ce0	418eee3f-cf93-4426-9e73-3dc8e3171d93
be1cbaeb-8fd7-4803-bd4f-a8b2b2907a29	418eee3f-cf93-4426-9e73-3dc8e3171d93
65774de5-08f9-46e3-87d6-2f9032507ce0	37c38e50-a57c-4179-89cd-563feea74c87
65774de5-08f9-46e3-87d6-2f9032507ce0	5267b07d-758f-498e-b420-ac4a24eedcb8
65774de5-08f9-46e3-87d6-2f9032507ce0	8908e4fd-9eaf-437a-8b88-e68fa8ed5d1f
65774de5-08f9-46e3-87d6-2f9032507ce0	0ce14efb-40a0-4182-9ffd-31ec528163d1
be1cbaeb-8fd7-4803-bd4f-a8b2b2907a29	0ce14efb-40a0-4182-9ffd-31ec528163d1
63774b67-00a6-411a-b099-22fa7ed90810	0ce14efb-40a0-4182-9ffd-31ec528163d1
65774de5-08f9-46e3-87d6-2f9032507ce0	8c0ab4f7-563d-469c-a35b-f334ece2bde4
be1cbaeb-8fd7-4803-bd4f-a8b2b2907a29	8c0ab4f7-563d-469c-a35b-f334ece2bde4
65774de5-08f9-46e3-87d6-2f9032507ce0	6577048b-0306-4eb6-a610-9a61e35e8ac5
be1cbaeb-8fd7-4803-bd4f-a8b2b2907a29	6577048b-0306-4eb6-a610-9a61e35e8ac5
63774b67-00a6-411a-b099-22fa7ed90810	6577048b-0306-4eb6-a610-9a61e35e8ac5
65774de5-08f9-46e3-87d6-2f9032507ce0	5324a0c6-9b44-4559-8afe-1b15233ea73d
63774b67-00a6-411a-b099-22fa7ed90810	5324a0c6-9b44-4559-8afe-1b15233ea73d
65774de5-08f9-46e3-87d6-2f9032507ce0	e7e260ed-b665-4029-9317-3efc148fb3e0
65774de5-08f9-46e3-87d6-2f9032507ce0	946820d8-8820-4753-878c-aae47f988e9f
65774de5-08f9-46e3-87d6-2f9032507ce0	0289f99c-b7e1-4a30-aa1b-cb9ee7267e31
be1cbaeb-8fd7-4803-bd4f-a8b2b2907a29	0289f99c-b7e1-4a30-aa1b-cb9ee7267e31
63774b67-00a6-411a-b099-22fa7ed90810	0289f99c-b7e1-4a30-aa1b-cb9ee7267e31
65774de5-08f9-46e3-87d6-2f9032507ce0	0359f49c-d93a-40ad-a3bf-d4d8cc09a7fe
775b0397-028c-4a49-9fd5-91941ad25b0a	946820d8-8820-4753-878c-aae47f988e9f
0fdba9a4-3da1-44b1-aebf-88076e9c872c	946820d8-8820-4753-878c-aae47f988e9f
65774de5-08f9-46e3-87d6-2f9032507ce0	7db79df3-7322-4391-aaf9-8db7fd08c975
3ab2ade9-3f63-4d9a-8545-3370144d1f17	946820d8-8820-4753-878c-aae47f988e9f
d44f92ec-d977-4818-9c22-f8e7b0592c6f	946820d8-8820-4753-878c-aae47f988e9f
decaffc6-01e2-406e-9eb3-8b109247193f	946820d8-8820-4753-878c-aae47f988e9f
d9feabcd-dc99-451f-96b4-f69cbd08f4dc	946820d8-8820-4753-878c-aae47f988e9f
61bbc1c4-afcf-445f-8b9d-2d2fe1f8bd2e	946820d8-8820-4753-878c-aae47f988e9f
f9b148d0-f76f-464a-afad-6c5ea2326db5	946820d8-8820-4753-878c-aae47f988e9f
73bde062-5027-4f95-85ea-a079f09f18a9	946820d8-8820-4753-878c-aae47f988e9f
a02ac919-f275-4f26-80e0-eb96398dda30	946820d8-8820-4753-878c-aae47f988e9f
0f0c5a32-3475-4b40-ab17-5ea406773d96	946820d8-8820-4753-878c-aae47f988e9f
e90c6979-1080-47ad-99ea-94677717fb6f	946820d8-8820-4753-878c-aae47f988e9f
\.


--
-- Data for Name: roles; Type: TABLE DATA; Schema: public; Owner: mikrotik_manager
--

COPY public.roles (id, name, description, created_at) FROM stdin;
65774de5-08f9-46e3-87d6-2f9032507ce0	admin	Rôle système admin	2026-12-06 19:31:39.755227+03
be1cbaeb-8fd7-4803-bd4f-a8b2b2907a29	operator	Rôle système operator	2026-12-06 19:31:39.755246+03
63774b67-00a6-411a-b099-22fa7ed90810	reader	Rôle système reader	2026-12-06 19:31:39.755253+03
775b0397-028c-4a49-9fd5-91941ad25b0a	p2b2_9328095875d5_manager	test role	2026-12-06 19:31:47.181563+03
0fdba9a4-3da1-44b1-aebf-88076e9c872c	p2b2_fe6f0d3ed30c_manager	test role	2026-12-06 19:33:07.043637+03
3ab2ade9-3f63-4d9a-8545-3370144d1f17	p2b2_01a74ffc2475_manager	test role	2026-12-06 19:37:27.69047+03
d44f92ec-d977-4818-9c22-f8e7b0592c6f	p2b2_c1163520c1d8_manager	test role	2026-12-06 19:47:25.81435+03
decaffc6-01e2-406e-9eb3-8b109247193f	p2b2_b88f351073db_manager	test role	2026-12-06 21:37:21.328817+03
d9feabcd-dc99-451f-96b4-f69cbd08f4dc	p2b2_94955d136fc7_manager	test role	2026-12-06 21:38:26.51983+03
61bbc1c4-afcf-445f-8b9d-2d2fe1f8bd2e	p2b2_215a379dd0c4_manager	test role	2026-12-07 09:48:02.572912+03
f9b148d0-f76f-464a-afad-6c5ea2326db5	p2b2_4eb8052ae0e0_manager	test role	2026-12-07 10:28:05.906391+03
73bde062-5027-4f95-85ea-a079f09f18a9	p2b2_0f729e49c077_manager	test role	2026-12-07 11:46:30.341509+03
a02ac919-f275-4f26-80e0-eb96398dda30	p2b2_070c01893bbf_manager	test role	2026-12-07 11:53:53.473516+03
0f0c5a32-3475-4b40-ab17-5ea406773d96	p2b2_03d374d4ca31_manager	test role	2026-12-07 11:54:33.061359+03
e90c6979-1080-47ad-99ea-94677717fb6f	p2b2_8c9c56b785f7_manager	test role	2026-12-07 11:56:21.654647+03
\.


--
-- Data for Name: user_roles; Type: TABLE DATA; Schema: public; Owner: mikrotik_manager
--

COPY public.user_roles (user_id, role_id) FROM stdin;
\.


--
-- Data for Name: user_sessions; Type: TABLE DATA; Schema: public; Owner: mikrotik_manager
--

COPY public.user_sessions (id, user_id, session_token_hash, csrf_token_hash, expires_at, created_at, last_activity_at, revoked_at) FROM stdin;
\.


--
-- Data for Name: users; Type: TABLE DATA; Schema: public; Owner: mikrotik_manager
--

COPY public.users (id, username, display_name, password_hash, is_active, created_at, updated_at, last_login_at) FROM stdin;
\.


--
-- Name: alembic_version alembic_version_pkc; Type: CONSTRAINT; Schema: public; Owner: mikrotik_manager
--

ALTER TABLE ONLY public.alembic_version
    ADD CONSTRAINT alembic_version_pkc PRIMARY KEY (version_num);


--
-- Name: permissions pk_permissions; Type: CONSTRAINT; Schema: public; Owner: mikrotik_manager
--

ALTER TABLE ONLY public.permissions
    ADD CONSTRAINT pk_permissions PRIMARY KEY (id);


--
-- Name: role_permissions pk_role_permissions; Type: CONSTRAINT; Schema: public; Owner: mikrotik_manager
--

ALTER TABLE ONLY public.role_permissions
    ADD CONSTRAINT pk_role_permissions PRIMARY KEY (role_id, permission_id);


--
-- Name: roles pk_roles; Type: CONSTRAINT; Schema: public; Owner: mikrotik_manager
--

ALTER TABLE ONLY public.roles
    ADD CONSTRAINT pk_roles PRIMARY KEY (id);


--
-- Name: user_roles pk_user_roles; Type: CONSTRAINT; Schema: public; Owner: mikrotik_manager
--

ALTER TABLE ONLY public.user_roles
    ADD CONSTRAINT pk_user_roles PRIMARY KEY (user_id, role_id);


--
-- Name: user_sessions pk_user_sessions; Type: CONSTRAINT; Schema: public; Owner: mikrotik_manager
--

ALTER TABLE ONLY public.user_sessions
    ADD CONSTRAINT pk_user_sessions PRIMARY KEY (id);


--
-- Name: users pk_users; Type: CONSTRAINT; Schema: public; Owner: mikrotik_manager
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT pk_users PRIMARY KEY (id);


--
-- Name: permissions uq_permissions_code; Type: CONSTRAINT; Schema: public; Owner: mikrotik_manager
--

ALTER TABLE ONLY public.permissions
    ADD CONSTRAINT uq_permissions_code UNIQUE (code);


--
-- Name: roles uq_roles_name; Type: CONSTRAINT; Schema: public; Owner: mikrotik_manager
--

ALTER TABLE ONLY public.roles
    ADD CONSTRAINT uq_roles_name UNIQUE (name);


--
-- Name: user_sessions uq_user_sessions_session_token_hash; Type: CONSTRAINT; Schema: public; Owner: mikrotik_manager
--

ALTER TABLE ONLY public.user_sessions
    ADD CONSTRAINT uq_user_sessions_session_token_hash UNIQUE (session_token_hash);


--
-- Name: users uq_users_username; Type: CONSTRAINT; Schema: public; Owner: mikrotik_manager
--

ALTER TABLE ONLY public.users
    ADD CONSTRAINT uq_users_username UNIQUE (username);


--
-- Name: ix_role_permissions_permission_id; Type: INDEX; Schema: public; Owner: mikrotik_manager
--

CREATE INDEX ix_role_permissions_permission_id ON public.role_permissions USING btree (permission_id);


--
-- Name: ix_user_roles_role_id; Type: INDEX; Schema: public; Owner: mikrotik_manager
--

CREATE INDEX ix_user_roles_role_id ON public.user_roles USING btree (role_id);


--
-- Name: ix_user_sessions_expires_at; Type: INDEX; Schema: public; Owner: mikrotik_manager
--

CREATE INDEX ix_user_sessions_expires_at ON public.user_sessions USING btree (expires_at);


--
-- Name: ix_user_sessions_user_id_expires_at; Type: INDEX; Schema: public; Owner: mikrotik_manager
--

CREATE INDEX ix_user_sessions_user_id_expires_at ON public.user_sessions USING btree (user_id, expires_at);


--
-- Name: role_permissions fk_role_permissions_permission_id_permissions; Type: FK CONSTRAINT; Schema: public; Owner: mikrotik_manager
--

ALTER TABLE ONLY public.role_permissions
    ADD CONSTRAINT fk_role_permissions_permission_id_permissions FOREIGN KEY (permission_id) REFERENCES public.permissions(id) ON DELETE CASCADE;


--
-- Name: role_permissions fk_role_permissions_role_id_roles; Type: FK CONSTRAINT; Schema: public; Owner: mikrotik_manager
--

ALTER TABLE ONLY public.role_permissions
    ADD CONSTRAINT fk_role_permissions_role_id_roles FOREIGN KEY (role_id) REFERENCES public.roles(id) ON DELETE CASCADE;


--
-- Name: user_roles fk_user_roles_role_id_roles; Type: FK CONSTRAINT; Schema: public; Owner: mikrotik_manager
--

ALTER TABLE ONLY public.user_roles
    ADD CONSTRAINT fk_user_roles_role_id_roles FOREIGN KEY (role_id) REFERENCES public.roles(id) ON DELETE CASCADE;


--
-- Name: user_roles fk_user_roles_user_id_users; Type: FK CONSTRAINT; Schema: public; Owner: mikrotik_manager
--

ALTER TABLE ONLY public.user_roles
    ADD CONSTRAINT fk_user_roles_user_id_users FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: user_sessions fk_user_sessions_user_id_users; Type: FK CONSTRAINT; Schema: public; Owner: mikrotik_manager
--

ALTER TABLE ONLY public.user_sessions
    ADD CONSTRAINT fk_user_sessions_user_id_users FOREIGN KEY (user_id) REFERENCES public.users(id) ON DELETE CASCADE;


--
-- Name: SCHEMA public; Type: ACL; Schema: -; Owner: pg_database_owner
--

GRANT ALL ON SCHEMA public TO mikrotik_manager;


--
-- Name: DEFAULT PRIVILEGES FOR TABLES; Type: DEFAULT ACL; Schema: public; Owner: postgres
--

ALTER DEFAULT PRIVILEGES FOR ROLE postgres IN SCHEMA public GRANT ALL ON TABLES TO mikrotik_manager;


--
-- PostgreSQL database dump complete
--

\unrestrict WlymPoi9ZNWa9ZxStkaKJ6ulU0adITabKEvSLfceSHtljS10YLy4sbJzsl1hEsV

