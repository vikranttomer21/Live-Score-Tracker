document.addEventListener('DOMContentLoaded', () => {
    const matchUrl = document.body.dataset.matchUrl;

    async function updateScore() {
        if (!matchUrl) return;
        try {
            const response = await fetch(`/api/score?url=${matchUrl}`);
            const data = await response.json();

            if (data.error) {
                document.getElementById('live-event-display').innerText = `Error`;
                console.error('Backend Error:', data.error);
                return;
            }
            
            document.getElementById('team1-name').innerText = data.team1_name || 'Team 1';
            document.getElementById('team1-score').innerText = data.team1_score || '0-0';
            document.getElementById('overs').innerText = data.overs || '(0.0)';
            document.getElementById('toss-info').innerText = data.toss_info || '...';
            document.getElementById('crr-label').innerText = `CRR: ${data.crr || '-.--'}`;

            const eventDisplay = document.getElementById('live-event-display');
            const liveEvent = data.live_event || 'Live';
            eventDisplay.innerText = liveEvent;
            eventDisplay.className = 'live-event'; 
            if (['W', '4', '6'].includes(liveEvent)) {
                eventDisplay.classList.add('event-' + liveEvent.toLowerCase());
            }

            document.getElementById('batsman1-name').innerText = data.batsman1_name || 'Batsman 1';
            document.getElementById('batsman1-score').innerText = data.batsman1_score || '...';
            document.getElementById('batsman2-name').innerText = data.batsman2_name || 'Batsman 2';
            document.getElementById('batsman2-score').innerText = data.batsman2_score || '...';
            document.getElementById('bowler-name').innerText = data.bowler_name || 'Bowler';
            document.getElementById('bowler-figures').innerText = data.bowler_figures || '...';

            const commentaryList = document.getElementById('commentary-list');
            commentaryList.innerHTML = '';
            if (data.commentary_feed && data.commentary_feed.length > 0) {
                data.commentary_feed.forEach(entry => {
                    const li = document.createElement('li');
                    li.textContent = entry.text;
                    commentaryList.appendChild(li);
                });
            } else {
                commentaryList.innerHTML = '<li>Waiting for commentary...</li>';
            }

        } catch (error) { 
            console.error('Error fetching live score:', error);
            document.getElementById('live-event-display').innerText = 'Network Error';
        }
    }
    updateScore();
    setInterval(updateScore, 5000); 
});