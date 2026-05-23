(async function () {
  const dataUrl = "../data/afl-2026-live.json";
  const routes = {
    dashboard: "../dashboard_afl_stats_tracker/code.html",
    players: "../player_explorer/code.html",
    rankings: "../global_top_100_rankings/code.html",
    teams: "../team_insights_rankings/code.html",
    profile: "../player_profile_detailed_analytics/code.html",
  };

  function text(selector, value, root = document) {
    const node = root.querySelector(selector);
    if (node && value !== undefined && value !== null) node.textContent = value;
  }

  function completedRoundLabel(data) {
    return data.completed_round ? `Round ${data.completed_round}` : "current 2026 snapshot";
  }

  function playerUrl(player) {
    return `${routes.profile}?player=${encodeURIComponent(player.name)}`;
  }

  function escapeHtml(value) {
    return String(value)
      .replace(/&/g, "&amp;")
      .replace(/</g, "&lt;")
      .replace(/>/g, "&gt;")
      .replace(/"/g, "&quot;");
  }

  function go(url) {
    location.href = url;
  }

  function makeClickable(node, url, label) {
    if (!node) return;
    node.classList.add("cursor-pointer");
    node.tabIndex = 0;
    node.setAttribute("role", "link");
    if (label) node.setAttribute("aria-label", label);
    node.addEventListener("click", (event) => {
      if (event.target.closest("a, button, input")) return;
      go(url);
    });
    node.addEventListener("keydown", (event) => {
      if (event.key === "Enter" || event.key === " ") {
        event.preventDefault();
        go(url);
      }
    });
  }

  function setupShellNavigation() {
    const navTargets = [
      ["dashboard", routes.dashboard],
      ["person_search", routes.players],
      ["leaderboard", routes.rankings],
      ["groups", routes.teams],
      ["account_circle", routes.profile],
    ];

    navTargets.forEach(([icon, url]) => {
      document.querySelectorAll("nav span.material-symbols-outlined").forEach((span) => {
        if (span.textContent.trim() !== icon) return;
        const item = span.closest("a, div");
        if (!item) return;
        if (item.tagName === "A") item.href = url;
        makeClickable(item, url);
      });
    });

    document.querySelectorAll("header .material-symbols-outlined").forEach((icon) => {
      const name = icon.textContent.trim();
      if (name === "menu") makeClickable(icon, routes.dashboard, "Open dashboard");
      if (name === "search") makeClickable(icon, `${routes.players}#search`, "Search players");
    });

    document.querySelectorAll("button").forEach((button) => {
      const label = button.textContent.trim().toLowerCase();
      if (label.includes("view all") || label.includes("data:") || label.includes("export")) {
        button.addEventListener("click", () => go(routes.rankings));
      }
      if (label.includes("full ladder")) {
        button.addEventListener("click", () => go(routes.teams));
      }
      if (label.includes("detailed comparison")) {
        button.addEventListener("click", () => go(routes.players));
      }
    });
  }

  function initials(name) {
    return name
      .split(" ")
      .map((part) => part[0])
      .join("")
      .slice(0, 2)
      .toUpperCase();
  }

  function addStatus(data) {
    const main = document.querySelector("main");
    if (!main || document.querySelector("[data-afl-live-status]")) return;
    const updated = new Date(data.updated_at);
    const status = document.createElement("section");
    status.dataset.aflLiveStatus = "true";
    status.className =
      "mb-lg bg-primary-container border border-outline-variant rounded-xl p-md flex flex-col md:flex-row md:items-center md:justify-between gap-sm";
    status.innerHTML = `
      <div>
        <p class="font-label-caps text-label-caps text-on-primary-container uppercase">AFL 2026 live data</p>
        <p class="font-body-md text-on-surface">Updated from ${data.sources?.provider || "live data"}: ${completedRoundLabel(data)}.</p>
      </div>
      <a class="font-label-caps text-label-caps text-primary hover:underline" href="${data.sources.players}" target="_blank" rel="noreferrer">SOURCE</a>
    `;
    main.prepend(status);
  }

  function fillAvatar(container, label) {
    if (!container) return;
    container.innerHTML = `<div class="w-full h-full bg-primary-container text-primary flex items-center justify-center font-stat-huge text-[28px]">${label}</div>`;
  }

  function playerCard(player) {
    return `
      <div class="bg-surface-container border border-outline-variant rounded-xl overflow-hidden flex flex-col group hover:border-secondary-container/50 transition-colors cursor-pointer" data-player-name="${escapeHtml(player.name)}">
        <div class="relative h-36 w-full overflow-hidden bg-primary-container flex items-center justify-center">
          <div class="font-stat-huge text-[52px] text-primary">${escapeHtml(initials(player.name))}</div>
          <div class="absolute top-4 right-4 h-16 w-16 rounded-full bg-surface/90 backdrop-blur-md border border-outline-variant flex items-center justify-center">
            <span class="font-stat-huge text-[20px] text-secondary-container">${player.rating_100}</span>
          </div>
        </div>
        <div class="p-4 flex-1 flex flex-col justify-between">
          <div>
            <span class="font-label-caps text-label-caps text-on-surface-variant mb-1 block">${escapeHtml(player.team.toUpperCase())} • ${player.games} GM • TEAM #${player.team_rating_rank}</span>
            <h3 class="font-headline-md text-headline-md text-primary group-hover:text-secondary-container transition-colors">${escapeHtml(player.name)}</h3>
          </div>
          <div class="mt-4 grid grid-cols-3 gap-3">
            <div>
              <span class="font-label-caps text-[10px] text-outline block uppercase">Rating</span>
              <span class="font-stat-huge text-[20px] text-on-surface">${player.rating_100}</span>
            </div>
            <div>
              <span class="font-label-caps text-[10px] text-outline block uppercase">Disposals</span>
              <span class="font-stat-huge text-[20px] text-on-surface">${player.disposals}</span>
            </div>
            <div>
              <span class="font-label-caps text-[10px] text-outline block uppercase">Goals</span>
              <span class="font-stat-huge text-[20px] text-on-surface">${player.goals}</span>
            </div>
          </div>
          <div class="mt-4 flex justify-end">
            <span class="material-symbols-outlined text-outline group-hover:text-primary transition-colors">arrow_forward</span>
          </div>
        </div>
      </div>
    `;
  }

  function playerTableRow(player, index) {
    return `
      <tr class="hover:bg-surface-container-highest/50 transition-colors group cursor-pointer" data-player-name="${escapeHtml(player.name)}">
        <td class="p-md font-stat-huge text-headline-md text-on-surface-variant">${String(index + 1).padStart(2, "0")}</td>
        <td class="p-md">
          <div class="flex items-center gap-3">
            <div class="w-10 h-10 rounded-full bg-surface-container-highest overflow-hidden border border-outline-variant">
              <div class="w-full h-full bg-primary-container text-primary flex items-center justify-center font-label-caps text-label-caps">${escapeHtml(initials(player.name))}</div>
            </div>
            <div>
              <p class="font-body-md font-bold text-on-surface group-hover:text-primary transition-colors">${escapeHtml(player.name)}</p>
              <p class="text-caption text-outline sm:hidden">${escapeHtml(player.team.toUpperCase())}</p>
            </div>
          </div>
        </td>
        <td class="p-md font-label-caps text-label-caps text-on-surface-variant hidden sm:table-cell">${escapeHtml(player.team.toUpperCase())}</td>
        <td class="p-md font-stat-huge text-headline-md text-primary">${player.rating_100}</td>
        <td class="p-md text-right">
          <div class="inline-flex items-center gap-1 bg-green-500/10 text-green-500 px-2 py-0.5 rounded-full text-caption font-bold">
            <span class="material-symbols-outlined text-[14px]">insights</span>
            ${player.disposals} DI
          </div>
        </td>
      </tr>
    `;
  }

  function wirePlayerLinks(players, root = document) {
    root.querySelectorAll("[data-player-name]").forEach((node) => {
      const player = players.find((candidate) => candidate.name === node.dataset.playerName);
      if (player) makeClickable(node, playerUrl(player), `Open ${player.name}`);
    });
  }

  function updateDashboard(data) {
    const leader = data.leaders.rating[0];
    const disposalLeader = data.leaders.disposals[0];
    const goalLeader = data.leaders.goals[0];
    const clearanceLeader = data.leaders.clearances[0];
    const topTeam = data.ladder[0];

    text("section.mb-xl p", `AFL 2026 • ${completedRoundLabel(data).toUpperCase()} • LIVE SNAPSHOT`);
    text(".md\\:col-span-8 h3", `${topTeam.team} lead the 2026 ladder`);
    text(".md\\:col-span-8 .flex.gap-4 > div:nth-child(1) p:last-child", `${topTeam.points}`);
    text(".md\\:col-span-8 .flex.gap-4 > div:nth-child(1) p:first-child", "LADDER POINTS");
    text(".md\\:col-span-8 .flex.gap-4 > div:nth-child(2) p:last-child", `${topTeam.percentage}%`);
    text(".md\\:col-span-8 .flex.gap-4 > div:nth-child(2) p:first-child", "PERCENTAGE");
    text(".md\\:col-span-4 > div:nth-child(1) p:last-child", topTeam.team.slice(0, 3).toUpperCase());
    text(".md\\:col-span-4 > div:nth-child(1) .font-label-caps.text-\\[10px\\]", `${topTeam.wins}-${topTeam.draws}-${topTeam.losses}`);
    text(".md\\:col-span-4 > div:nth-child(2) .font-stat-huge", `${leader.rating_100}`);
    text(".md\\:col-span-4 > div:nth-child(2) .font-label-caps.text-outline", "/100");

    const cards = document.querySelectorAll(".grid.grid-cols-1.sm\\:grid-cols-2.lg\\:grid-cols-4 > div");
    [leader, disposalLeader, goalLeader, clearanceLeader].forEach((player, index) => {
      const card = cards[index];
      if (!card) return;
      fillAvatar(card.querySelector(".w-12.h-12"), initials(player.name));
      text("p.font-label-caps", `${player.team.toUpperCase()} • ${player.games} GM`, card);
      text("h4", player.name, card);
      const label = index === 0 ? "RATING" : index === 2 ? "GOALS" : index === 3 ? "CLEARANCES" : "DISPOSALS";
      const value = index === 0 ? player.rating_100 : index === 2 ? player.goals : index === 3 ? player.clearances : player.disposals;
      text(".border-t p:first-child", label, card);
      text(".border-t p:last-child", value, card);
      text(".absolute.inset-0", index === 0 ? "/100" : `${index + 1}`, card);
      makeClickable(card, playerUrl(player), `Open ${player.name}`);
    });

    makeClickable(document.querySelector(".md\\:col-span-8"), routes.teams, "Open ladder");
    makeClickable(document.querySelector(".md\\:col-span-4 > div:nth-child(1)"), routes.teams, "Open team rankings");
    makeClickable(document.querySelector(".md\\:col-span-4 > div:nth-child(2)"), playerUrl(leader), `Open ${leader.name}`);
  }

  function updateRankings(data) {
    const leaders = data.leaders.rating.slice(0, 100);
    text("main section p", `Season 2026 • ${data.sources?.provider || "Live data"} • ${completedRoundLabel(data)}`);
    text("main section h2", "Live Player Rankings");
    const podium = document.querySelectorAll("section.grid > div");
    [leaders[1], leaders[0], leaders[2]].forEach((player, index) => {
      const card = podium[index];
      if (!card) return;
      fillAvatar(card.querySelector(".rounded-full.overflow-hidden"), initials(player.name));
      text(".font-headline-md", player.name, card);
      text(".font-label-caps", player.team.toUpperCase(), card);
      text(".font-stat-huge.text-headline-md", `${player.rating_100}`, card);
      makeClickable(card, playerUrl(player), `Open ${player.name}`);
    });

    const tbody = document.querySelector("tbody");
    if (tbody) {
      tbody.innerHTML = leaders.map(playerTableRow).join("");
      wirePlayerLinks(leaders, tbody);
    }
  }

  function updateExplorer(data) {
    const params = new URLSearchParams(location.search);
    const teamCode = params.get("team");
    const allPlayers = [...data.players]
      .filter((player) => !teamCode || player.team_code === teamCode)
      .sort((a, b) => b.rating_100 - a.rating_100);
    const titleTarget = document.querySelector("main");
    if (teamCode && titleTarget && !document.querySelector("[data-team-heading]")) {
      const teamName = allPlayers[0]?.team || teamCode;
      const heading = document.createElement("section");
      heading.dataset.teamHeading = "true";
      heading.className = "mb-lg";
      heading.innerHTML = `<h2 class="font-headline-md text-headline-md text-on-surface">${teamName} player ratings</h2><p class="font-label-caps text-label-caps text-on-surface-variant uppercase mt-1">Sorted by 0-100 current-season score</p>`;
      titleTarget.insertBefore(heading, titleTarget.firstElementChild?.nextSibling || null);
    }
    const grid = document.querySelector(".grid.grid-cols-1.md\\:grid-cols-2.lg\\:grid-cols-3");
    const input = document.querySelector('input[type="text"]');

    function render() {
      const query = (input?.value || "").trim().toLowerCase();
      const players = allPlayers
        .filter((player) => !query || player.name.toLowerCase().includes(query) || player.team.toLowerCase().includes(query))
        .slice(0, 48);
      if (grid) {
        grid.innerHTML = players.map(playerCard).join("");
        wirePlayerLinks(players, grid);
      }
    }

    if (input) {
      input.addEventListener("input", render);
      if (location.hash === "#search") input.focus();
    }
    document.querySelectorAll(".bg-surface-container-high, .bg-primary-container").forEach((chip) => {
      const label = chip.textContent.trim().toLowerCase();
      if (label.includes("top rated")) chip.addEventListener("click", () => {
        allPlayers.sort((a, b) => b.rating_100 - a.rating_100);
        render();
      });
      if (label.includes("midfield")) chip.addEventListener("click", () => {
        if (input) input.value = "";
        render();
      });
      if (label.includes("forward")) chip.addEventListener("click", () => {
        if (input) input.value = "goals";
        const players = [...allPlayers].sort((a, b) => b.goals - a.goals).slice(0, 48);
        if (grid) {
          grid.innerHTML = players.map(playerCard).join("");
          wirePlayerLinks(players, grid);
        }
      });
    });
    render();
  }

  function updateTeams(data) {
    text("main section span", `AFL 2026 ladder • ${completedRoundLabel(data)}`);
    text("main section h2", "Live Team Rankings");
    const cards = document.querySelectorAll("section .grid.grid-cols-1.md\\:grid-cols-3 > div");
    [data.ladder[1], data.ladder[0], data.ladder[2]].forEach((team, index) => {
      const card = cards[index];
      if (!card) return;
      text("h3", team.team, card);
      text(".font-label-caps.text-outline, .font-label-caps.text-on-primary-container", `#${team.rank}`, card);
      text(".font-stat-huge", team.points, card);
      card.classList.add("cursor-pointer");
      card.addEventListener("click", () => {
        location.href = `../player_explorer/code.html?team=${team.team_code}`;
      });
    });
    document.querySelectorAll("button").forEach((button) => {
      const label = button.textContent.trim().toLowerCase();
      if (["points", "wins", "goals"].includes(label)) {
        button.addEventListener("click", () => {
          const key = label === "points" ? "points" : label === "wins" ? "wins" : "for";
          const top = [...data.ladder].sort((a, b) => b[key] - a[key])[0];
          if (top) go(`${routes.players}?team=${top.team_code}`);
        });
      }
    });
  }

  function updateProfile(data) {
    const params = new URLSearchParams(location.search);
    const requested = params.get("player");
    const player =
      data.players.find((candidate) => candidate.name === requested) ||
      data.players.find((candidate) => candidate.name === "Nick Daicos") ||
      data.leaders.rating[0];
    text("main h2", player.name);
    text(".inline-block", `${data.sources?.provider || "Live"} 2026 totals`);
    text(".absolute .font-stat-huge, .font-stat-huge.text-stat-huge.text-on-surface", player.rating_100);
    text(".font-label-caps.text-secondary-container", `${player.games} GM`);
    const stats = [
      ["DISPOSALS", player.disposals_avg, `${player.disposals} TOTAL`],
      ["GOALS", player.goals_avg, `${player.goals} TOTAL`],
      ["MARKS", player.marks, `${player.marks} TOTAL`],
      ["CLEARANCES", player.clearances_avg, `${player.clearances} TOTAL`],
    ];
    document.querySelectorAll("section.grid.grid-cols-2 > div").forEach((card, index) => {
      const item = stats[index];
      if (!item) return;
      text(".font-label-caps", item[0], card);
      text(".font-stat-huge", item[1], card);
      text(".mt-2", item[2], card);
    });
  }

  try {
    setupShellNavigation();
    const response = await fetch(dataUrl, { cache: "no-store" });
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const data = await response.json();
    addStatus(data);
    const path = location.pathname;
    if (path.includes("dashboard_afl_stats_tracker")) updateDashboard(data);
    if (path.includes("global_top_100_rankings")) updateRankings(data);
    if (path.includes("player_explorer")) updateExplorer(data);
    if (path.includes("team_insights_rankings")) updateTeams(data);
    if (path.includes("player_profile_detailed_analytics")) updateProfile(data);
  } catch (error) {
    console.warn("AFL 2026 live data unavailable", error);
  }
})();
