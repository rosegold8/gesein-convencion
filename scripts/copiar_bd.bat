@echo off
rem Copia una instantanea consistente de la BD del contenedor a data\gesein-copia.db
rem y muestra los inscritos. Doble clic o:  scripts\copiar_bd.bat
setlocal
cd /d "%~dp0.."
if not exist data mkdir data

docker exec gesein-convencion python -c "import sqlite3; s=sqlite3.connect('/data/gesein.db'); d=sqlite3.connect('/tmp/copia.db'); s.backup(d); d.close()" || goto :fin
docker cp gesein-convencion:/tmp/copia.db data\gesein-copia.db || goto :fin
docker exec gesein-convencion rm -f /tmp/copia.db

echo Copia guardada en %cd%\data\gesein-copia.db
echo.
python -c "import sqlite3; c=sqlite3.connect('data/gesein-copia.db'); rows=c.execute('select id,full_name,email,department,attends_bbq,attends_paintball,plus_one,created_at from registrations order by id').fetchall(); print(len(rows),'inscritos'); [print(r) for r in rows]"
:fin
pause
