document.addEventListener('DOMContentLoaded', () => {
    const matchUrl = document.body.dataset.matchUrl;

    async function updateMatchInfo() {
        if (!matchUrl) return;
        try {
            const response = await fetch(`/api/score?url=${matchUrl}`);
            const data = await response.json();

            if (data.error) {
                console.error('Backend Error:', data.error);
                return;
            }

            // Update Match Details section
            if (data.match_info_details) {
                document.getElementById('info-series').innerText = data.match_info_details.series || 'N/A';
                document.getElementById('info-date').innerText = data.match_info_details.date || 'N/A';
                document.getElementById('info-venue').innerText = data.match_info_details.venue || 'N/A';
            }

            // Update Playing XI section
            if (data.playing_xi) {
                const team1NameEl = document.getElementById('xi-team1-name');
                const team1ListEl = document.getElementById('xi-team1-list');
                const team2NameEl = document.getElementById('xi-team2-name');
                
                team1NameEl.innerText = data.playing_xi.team1_name || 'Team 1';
                team2NameEl.innerText = data.playing_xi.team2_name || 'Team 2';
                team1ListEl.innerHTML = '';

                if (data.playing_xi.team1 && data.playing_xi.team1.length > 0) {
                    data.playing_xi.team1.forEach(player => {
                        const li = document.createElement('li');
                        li.innerHTML = `${player.name} <span>(${player.role})</span>`;
                        team1ListEl.appendChild(li);
                    });
                } else {
                    team1ListEl.innerHTML = '<li>Playing XI not available.</li>';
                }
            }

        } catch (error) { 
            console.error('Error fetching match info:', error);
        }
    }

    updateMatchInfo();
    setInterval(updateMatchInfo, 5000);
});