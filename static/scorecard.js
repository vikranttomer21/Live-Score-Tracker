document.addEventListener('DOMContentLoaded', () => {
    const matchUrl = document.body.dataset.matchUrl;

    async function updateScorecard() {
        if (!matchUrl) return;
        try {
            const response = await fetch(`/api/score?url=${matchUrl}`);
            const data = await response.json();

            if (data.error) {
                console.error('Backend Error:', data.error);
                return;
            }

            document.getElementById('scorecard-team-name').innerText = `${data.team1_name || 'Team'} Scorecard`;

            const battingTableBody = document.getElementById('batting-table-body');
            const bowlingTableBody = document.getElementById('bowling-table-body');

            battingTableBody.innerHTML = '';
            bowlingTableBody.innerHTML = '';

            // Populate Batting Table
            if (data.batting_scorecard && data.batting_scorecard.length > 0) {
                data.batting_scorecard.forEach(player => {
                    const row = battingTableBody.insertRow();
                    row.innerHTML = `
                        <td class="player-name-cell">${player.name}</td>
                        <td class="dismissal-cell">${player.dismissal}</td>
                        <td>${player.R}</td>
                        <td>${player.B}</td>
                        <td>${player['4s']}</td>
                        <td>${player['6s']}</td>
                        <td>${player.SR}</td>
                    `;
                });
            } else {
                battingTableBody.innerHTML = '<tr><td colspan="7">Batting data not yet available.</td></tr>';
            }

            // Populate Bowling Table
            if (data.bowling_scorecard && data.bowling_scorecard.length > 0) {
                data.bowling_scorecard.forEach(player => {
                    const row = bowlingTableBody.insertRow();
                    row.innerHTML = `
                        <td class="player-name-cell">${player.name}</td>
                        <td>${player.O}</td>
                        <td>${player.M}</td>
                        <td>${player.R}</td>
                        <td>${player.W}</td>
                        <td>${player.ER}</td>
                    `;
                });
            } else {
                bowlingTableBody.innerHTML = '<tr><td colspan="6">Bowling data not yet available.</td></tr>';
            }
        } catch (error) { 
            console.error('Error fetching scorecard data:', error);
        }
    }
    
    updateScorecard();
    setInterval(updateScorecard, 5000);
});