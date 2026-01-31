function saveCoins() {
    const checkedCoins = Array.from(document.querySelectorAll(".coins input:checked"))
        .map(input => input.value);

    fetch("/select-coins", {
        method: "POST",
        headers: {
            "Content-Type": "application/json"
        },
        body: JSON.stringify({ coins: checkedCoins })
    })
    .then(res => res.json())
    .then(data => {
        if (data.status) {
            alert("Coins saved!");
            updateSelectedCoins(checkedCoins);
        } else {
            alert(data.error);
        }
    });
}

function startBot() {
    fetch("/start-bot")
    .then(res => res.json())
    .then(data => {
        if (data.status) {
            alert("Bot started!");
        } else {
            alert(data.error);
        }
    });
}

function updateSelectedCoins(coins) {
    const selectedUl = document.getElementById("selected");
    selectedUl.innerHTML = "";
    coins.forEach(c => {
        const li = document.createElement("li");
        li.textContent = c;
        selectedUl.appendChild(li);
    });
}
