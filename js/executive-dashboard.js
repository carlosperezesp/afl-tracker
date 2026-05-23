(async function () {
  const dataUrl = "../data/afl-2026-live.json";
  const historyUrl = "../data/afl-player-history.json";
  const fixturesUrl = "../data/afl-2026-fixtures.json";

  const categories = [
    { key: "rating_100", label: "Score", suffix: "" },
    { key: "disposals", label: "Disposals", suffix: "disp" },
    { key: "goals", label: "Goles", suffix: "gl" },
    { key: "clearances", label: "Clearances", suffix: "clr" },
    { key: "tackles", label: "Tackles", suffix: "tkl" },
    { key: "marks", label: "Marks", suffix: "mk" },
    { key: "afl_fantasy", label: "AFL Fantasy", suffix: "pts" },
    { key: "supercoach", label: "SuperCoach", suffix: "pts" },
  ];

  const teamCodeAliases = {
    NT: "NM",
    PT: "PA",
    ST: "SK",
  };

  const clubColors = {
    AD: ["#002b5c", "#e31837", "#ffffff"],
    BR: ["#7a003c", "#f2a900", "#ffffff"],
    CA: ["#031a3d", "#ffffff", "#ffffff"],
    CO: ["#111827", "#ffffff", "#ffffff"],
    ES: ["#111827", "#cc2031", "#ffffff"],
    FR: ["#2a0a59", "#ffffff", "#ffffff"],
    GC: ["#e11d2e", "#f5c400", "#ffffff"],
    GE: ["#002b5c", "#ffffff", "#ffffff"],
    GW: ["#f15a24", "#343434", "#ffffff"],
    HA: ["#4b2a18", "#f3c300", "#ffffff"],
    ME: ["#071d49", "#d71920", "#ffffff"],
    NM: ["#005eb8", "#ffffff", "#ffffff"],
    PA: ["#111827", "#00a3ad", "#ffffff"],
    RI: ["#111827", "#f5c400", "#ffffff"],
    SK: ["#111827", "#ed1b2f", "#ffffff"],
    SY: ["#d71920", "#ffffff", "#ffffff"],
    WB: ["#0057b8", "#ed1b2f", "#ffffff"],
    WC: ["#003087", "#f2a900", "#ffffff"],
  };

  const nameToCode = {
    adelaide: "AD",
    brisbane: "BR",
    carlton: "CA",
    collingwood: "CO",
    essendon: "ES",
    fremantle: "FR",
    geelong: "GE",
    "gold coast": "GC",
    "greater western sydney": "GW",
    gws: "GW",
    hawthorn: "HA",
    melbourne: "ME",
    "north melbourne": "NM",
    "port adelaide": "PA",
    richmond: "RI",
    "st kilda": "SK",
    sydney: "SY",
    "western bulldogs": "WB",
    "west coast": "WC",
  };

  const $ = (selector, root = document) => root.querySelector(selector);
  const $$ = (selector, root = document) => Array.from(root.querySelectorAll(selector));
  const fmt = new Intl.NumberFormat("en-AU");

  let data;
  let fixtures = { recent_round: { games: [] }, next_round: { games: [] } };
  let history = { players: {} };
  let selectedCategory = categories[0];
  let selectedTeamCode = "";

  function safe(value) {
    return String(value ?? "")
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function teamLabel(team) {
    return String(team || "").replace(/-/g, " ").replace(/\b\w/g, (char) => char.toUpperCase());
  }

  function teamCode(team) {
    const code = team.team_code || team.team_id?.slice(0, 2).toUpperCase() || team.team.slice(0, 2).toUpperCase();
    return teamCodeAliases[code] || code;
  }

  function colorsForCode(code) {
    return clubColors[teamCodeAliases[code] || code] || ["#2563eb", "#ffffff", "#ffffff"];
  }

  function clubStyle(code) {
    const [primary, secondary, text] = colorsForCode(code);
    return `--club-primary: ${primary}; --club-secondary: ${secondary}; --club-text: ${text};`;
  }

  function playerCode(player) {
    return teamCodeAliases[player.team_code] || player.team_code;
  }

  function codeFromName(name) {
    return nameToCode[String(name || "").toLowerCase()] || "";
  }

  function sortedPlayers(key, limit = 10, list = data.players) {
    return [...list].sort((a, b) => Number(b[key] || 0) - Number(a[key] || 0)).slice(0, limit);
  }

  function trafficForRank(rank) {
    if (rank <= 8) return ["Finals", "var(--status-green)"];
    if (rank <= 12) return ["Chase", "var(--status-yellow)"];
    return ["Alert", "var(--status-red)"];
  }

  function sparkline(color = "#2563eb") {
    return `
      <svg class="sparkline" viewBox="0 0 84 28" aria-hidden="true">
        <polyline points="2,22 16,18 30,20 44,10 58,13 72,5 82,8" fill="none" stroke="${color}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"></polyline>
      </svg>
    `;
  }

  function kpi(label, value, sub, color = "#2563eb") {
    return `
      <article class="kpi-card">
        <p class="kpi-label">${safe(label)}</p>
        <div class="kpi-value">${safe(value)}</div>
        <p class="kpi-sub">${sparkline(color)}<span>${safe(sub)}</span></p>
      </article>
    `;
  }

  function renderMeta() {
    const updated = new Date(data.updated_at);
    $("#updatedAt").textContent = `Actualizado ${updated.toLocaleString("es-ES", {
      day: "2-digit",
      month: "short",
      hour: "2-digit",
      minute: "2-digit",
    })}`;
  }

  function renderClassification() {
    const leader = data.ladder[0];
    const topPlayer = data.leaders.rating[0];
    const totalPoints = data.ladder.reduce((sum, team) => sum + Number(team.points || 0), 0);
    const averagePercentage = data.ladder.reduce((sum, team) => sum + Number(team.percentage || 0), 0) / data.ladder.length;

    $("#classificationKpis").innerHTML = [
      kpi("Líder", leader.team, `${leader.points} puntos · ${leader.percentage}%`, "#22c55e"),
      kpi("Mejor score", topPlayer.rating_100, topPlayer.name, "#2563eb"),
      kpi("Equipos", data.ladder.length, `${totalPoints} puntos acumulados`, "#64748b"),
      kpi("Porcentaje medio", averagePercentage.toFixed(1), "Referencia de eficiencia", "#f59e0b"),
    ].join("");

    $("#ladderRows").innerHTML = data.ladder
      .map((team) => {
        const [label, color] = trafficForRank(team.rank);
        return `
          <tr>
            <td class="mono">${team.rank}</td>
            <td style="${clubStyle(teamCode(team))}"><span class="team-chip"><span class="team-name">${safe(team.team)}</span></span></td>
            <td class="mono">${team.played ?? "-"}</td>
            <td class="mono">${team.wins ?? "-"}</td>
            <td class="mono">${team.losses ?? "-"}</td>
            <td class="mono">${team.points ?? "-"}</td>
            <td class="mono">${team.percentage ?? "-"}%</td>
            <td><span class="traffic" style="--traffic-color: ${color}">${label}</span></td>
          </tr>
        `;
      })
      .join("");
  }

  function matchCard(match, upcoming = false) {
    const homeScore = match.homeScore ?? match.home_score;
    const awayScore = match.awayScore ?? match.away_score;
    const dateValue = match.local_time || match.date;
    const date = dateValue
      ? new Date(dateValue.replace(" ", "T")).toLocaleDateString("es-ES", { day: "2-digit", month: "short" })
      : match.date;
    const score =
      homeScore === null || homeScore === undefined
        ? '<span class="score">vs</span>'
        : `<span class="score">${homeScore} - ${awayScore}</span>`;
    const status = upcoming ? "Programado" : match.is_complete ? "Final" : match.status || "Pendiente";
    return `
      <article class="match-card" style="${clubStyle(codeFromName(match.home))}">
        <div class="match-top">
          <span>${safe(date)}</span>
          <span>${safe(status)} · ${safe(match.venue)}</span>
        </div>
        <div class="scoreline">
          <strong class="match-team" style="${clubStyle(codeFromName(match.home))}"><span class="club-mark"></span>${safe(match.home)}</strong>
          ${score}
          <strong class="match-team" style="${clubStyle(codeFromName(match.away))}">${safe(match.away)}<span class="club-mark"></span></strong>
        </div>
      </article>
    `;
  }

  function renderRounds() {
    const recent = fixtures.recent_round || { games: [] };
    const next = fixtures.next_round || { games: [] };
    const recentBadge = $("#rounds .card:nth-child(1) .badge");
    const nextBadge = $("#rounds .card:nth-child(2) .badge");
    if (recentBadge) recentBadge.textContent = recent.round_name || "Última";
    if (nextBadge) nextBadge.textContent = next.round_name || "Próxima";
    $("#lastRound").innerHTML = recent.games.length
      ? recent.games.map((match) => matchCard(match)).join("")
      : '<div class="list-row"><div class="list-main"><strong>Sin datos de jornada</strong><span>Ejecuta el actualizador para generar fixtures.</span></div></div>';
    $("#nextRound").innerHTML = next.games.length
      ? next.games.map((match) => matchCard(match, true)).join("")
      : '<div class="list-row"><div class="list-main"><strong>Sin próxima jornada</strong><span>No hay fixtures futuros publicados en la fuente.</span></div></div>';
  }

  function renderTeamCards() {
    if (!selectedTeamCode && data.ladder[0]) selectedTeamCode = teamCode(data.ladder[0]);
    $("#teamCards").innerHTML = data.ladder
      .map((team) => {
        const code = teamCode(team);
        return `
          <button class="team-card ${code === selectedTeamCode ? "is-selected" : ""}" data-team="${safe(code)}" style="${clubStyle(code)}" type="button">
            <div class="team-card-head">
              <span class="team-abbr">${safe(code)}</span>
              <span class="mono">#${team.rank}</span>
            </div>
            <strong>${safe(team.team)}</strong>
            <p class="team-record">${team.wins}-${team.draws || 0}-${team.losses} · ${team.points} pts · ${team.percentage}%</p>
          </button>
        `;
      })
      .join("");

    $$(".team-card").forEach((button) => {
      button.addEventListener("click", () => {
        selectedTeamCode = button.dataset.team;
        renderTeamCards();
        renderSelectedTeam();
      });
    });
  }

  function row(player, value, suffix = "", secondary = "") {
    const playerHistory = history.players[player.name];
    const delta = playerHistory?.delta;
    const deltaClass = delta === null || delta === undefined ? "delta-flat" : delta >= 0 ? "delta-up" : "delta-down";
    const deltaText = delta === null || delta === undefined ? "NEW" : `${delta >= 0 ? "↑" : "↓"} ${Math.abs(delta).toFixed(1)}`;
    const sampleText = player.small_sample ? ` · muestra ${player.games}/5` : "";
    return `
      <button class="list-row player-action" style="${clubStyle(playerCode(player))}" data-player="${safe(player.name)}" type="button">
        <div class="list-main">
          <strong><span class="team-chip">${safe(player.name)}</span></strong>
          <span>${safe(secondary || teamLabel(player.team))} · Score ${player.rating_100}${safe(sampleText)}</span>
        </div>
        <span class="score-cluster">
          <span class="score-pill">${safe(value)}${suffix ? ` ${safe(suffix)}` : ""}</span>
          <span class="delta-pill ${deltaClass}" title="Diferencia vs media histórica comparable">${safe(deltaText)}</span>
        </span>
      </button>
    `;
  }

  function renderSelectedTeam() {
    const team = data.ladder.find((item) => teamCode(item) === selectedTeamCode) || data.ladder[0];
    const code = teamCode(team);
    const players = sortedPlayers("rating_100", 18, data.players.filter((player) => player.team_code === code));
    $("#selectedTeamTitle").textContent = team.team;
    $("#selectedTeamCount").textContent = `${players.length} jugadores`;
    $("#teamPlayers").innerHTML = players.length
      ? players.map((player) => row(player, player.rating_100, "", `${player.games} PJ`)).join("")
      : '<div class="list-row"><div class="list-main"><strong>Sin jugadores vinculados</strong><span>El código del equipo no aparece en el dataset.</span></div></div>';
    wirePlayerActions($("#teamPlayers"));
  }

  function renderTeams() {
    renderTeamCards();
    renderSelectedTeam();
  }

  function renderCategoryTabs() {
    $("#categoryTabs").innerHTML = categories
      .map(
        (category) => `
          <button class="category-button ${category.key === selectedCategory.key ? "is-active" : ""}" data-category="${category.key}" type="button">
            ${safe(category.label)}
          </button>
        `
      )
      .join("");

    $$(".category-button").forEach((button) => {
      button.addEventListener("click", () => {
        selectedCategory = categories.find((category) => category.key === button.dataset.category) || categories[0];
        renderPlayers();
      });
    });
  }

  function renderCategoryList() {
    $("#categoryTitle").textContent = `Top 10 por ${selectedCategory.label.toLowerCase()}`;
    $("#categoryList").innerHTML = sortedPlayers(selectedCategory.key).map((player) => {
      const raw = player[selectedCategory.key] ?? 0;
      const value = Number.isInteger(raw) ? fmt.format(raw) : raw;
      return row(player, value, selectedCategory.suffix);
    }).join("");
    wirePlayerActions($("#categoryList"));
  }

  function renderSearch() {
    const query = $("#playerSearch").value.trim().toLowerCase();
    const results = data.players
      .filter((player) => {
        if (!query) return true;
        return player.name.toLowerCase().includes(query) || teamLabel(player.team).toLowerCase().includes(query);
      })
      .sort((a, b) => b.rating_100 - a.rating_100)
      .slice(0, 20);

    $("#searchCount").textContent = `${results.length}`;
    $("#searchResults").innerHTML = results.map((player) => row(player, player.rating_100)).join("");
    wirePlayerActions($("#searchResults"));
  }

  function wirePlayerActions(root) {
    $$(".player-action", root).forEach((button) => {
      button.addEventListener("click", () => openPlayer(button.dataset.player));
    });
  }

  function openPlayer(name) {
    const player = data.players.find((item) => item.name === name);
    if (!player) return;
    const record = history.players[name];
    const seasons = record?.seasons || [
      {
        year: 2026,
        team_code: playerCode(player),
        team: player.team,
        games: player.games,
        score: player.rating_100,
        current: true,
      },
    ];
    const delta = record?.delta;
    const avg = record?.historical_avg;
    const deltaClass = delta === null || delta === undefined ? "delta-flat" : delta >= 0 ? "delta-up" : "delta-down";
    const deltaText = delta === null || delta === undefined ? "Sin media histórica" : `${delta >= 0 ? "↑" : "↓"} ${Math.abs(delta).toFixed(1)} vs media`;

    $("#drawerTeam").textContent = `${teamLabel(player.team)} · ${player.games} PJ`;
    $("#drawerTitle").textContent = player.name;
    $("#drawerScore").textContent = player.rating_100;
    $("#drawerSummary").innerHTML = `
      <span class="delta-pill ${deltaClass}">${safe(deltaText)}</span>
      <p>Media histórica comparable: <strong>${avg === null || avg === undefined ? "N/A" : avg}</strong></p>
      <p>Score comparable 2026: <strong>${record?.current_comparable_score ?? "N/A"}</strong></p>
      <p>Score base 2026: <strong>${player.rating_base_100 ?? player.rating_100}</strong></p>
      <p>Confianza por partidos: <strong>${Math.round((player.sample_confidence ?? 1) * 100)}%</strong></p>
      <p>Temporadas registradas: <strong>${seasons.length}</strong></p>
    `;
    $("#drawerSeasons").innerHTML = seasons
      .slice()
      .reverse()
      .map((season) => {
        const code = season.team_code || playerCode(player);
        return `
          <div class="season-row" style="${clubStyle(code)}">
            <strong class="mono">${season.year}</strong>
            <div>
              <div class="season-bar"><span style="--score-width: ${Number(season.score || 0)}%"></span></div>
              <div class="season-meta">${safe(teamLabel(season.team))} · ${season.games || 0} PJ${season.small_sample ? " · muestra pequeña" : ""}${season.current ? " · actual" : ""}</div>
            </div>
            <span class="score-pill">${season.score ?? "-"}</span>
          </div>
        `;
      })
      .join("");
    $("#playerDrawer").classList.add("is-open");
    $("#playerDrawer").setAttribute("aria-hidden", "false");
  }

  function closePlayer() {
    $("#playerDrawer").classList.remove("is-open");
    $("#playerDrawer").setAttribute("aria-hidden", "true");
  }

  function renderPlayers() {
    renderCategoryTabs();
    renderCategoryList();
    renderSearch();
    renderHistoricalTop();
  }

  function renderHistoricalTop() {
    const start = history.historical_year_start || 2012;
    const end = history.current_year || 2026;
    $("#historicalRange").textContent = `Promedio de temporadas disponibles desde ${start} hasta ${end}. Mínimo 3 temporadas históricas.`;
    const historicalPlayers = Object.values(history.players || {})
      .map((record) => ({
        record,
        player: data.players.find((item) => item.name === record.name),
        historicalSeasons: record.seasons.filter((season) => season.year < 2026).length,
      }))
      .filter((item) => item.player && item.record.historical_avg !== null && item.historicalSeasons >= 3)
      .sort((a, b) => b.record.historical_avg - a.record.historical_avg)
      .slice(0, 20);

    $("#historicalTop").innerHTML = historicalPlayers
      .map((item, index) => {
        const player = item.player;
        return `
          <button class="list-row player-action" style="${clubStyle(playerCode(player))}" data-player="${safe(player.name)}" type="button">
            <div class="list-main">
              <strong><span class="team-chip">${String(index + 1).padStart(2, "0")} · ${safe(player.name)}</span></strong>
              <span>${item.historicalSeasons} temporadas · actual ${player.rating_100} · comp. 2026 ${item.record.current_comparable_score ?? "N/A"}</span>
            </div>
            <span class="score-cluster">
              <span class="score-pill">${item.record.historical_avg}</span>
            </span>
          </button>
        `;
      })
      .join("");
    wirePlayerActions($("#historicalTop"));
  }

  function setupTabs() {
    $$(".tab").forEach((button) => {
      button.addEventListener("click", () => {
        $$(".tab").forEach((tab) => tab.classList.toggle("is-active", tab === button));
        $$(".panel").forEach((panel) => panel.classList.toggle("is-active", panel.id === button.dataset.tab));
      });
    });
  }

  function setupSearch() {
    $("#playerSearch").addEventListener("input", renderSearch);
  }

  function setupDrawer() {
    $$("[data-close-player]").forEach((node) => node.addEventListener("click", closePlayer));
    document.addEventListener("keydown", (event) => {
      if (event.key === "Escape") closePlayer();
    });
  }

  try {
    setupTabs();
    const [response, historyResponse, fixturesResponse] = await Promise.all([
      fetch(dataUrl, { cache: "no-store" }),
      fetch(historyUrl, { cache: "no-store" }),
      fetch(fixturesUrl, { cache: "no-store" }),
    ]);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    data = await response.json();
    if (historyResponse.ok) history = await historyResponse.json();
    if (fixturesResponse.ok) fixtures = await fixturesResponse.json();
    renderMeta();
    renderClassification();
    renderRounds();
    renderTeams();
    renderPlayers();
    setupSearch();
    setupDrawer();
  } catch (error) {
    document.body.innerHTML = `
      <main class="app-shell">
        <section class="card">
          <h1>No se pudieron cargar los datos</h1>
          <p class="section-note">${safe(error.message)}</p>
        </section>
      </main>
    `;
  }
})();
