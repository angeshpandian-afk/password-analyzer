$("#quiz").addEventListener("submit", (event) => {
  event.preventDefault();
  const questions = [...document.querySelectorAll(".question")];
  let score = 0;
  questions.forEach((q) => {
    const picked = q.querySelector("input:checked");
    const correct = picked !== null && picked.value === q.dataset.answer;
    score += correct ? 1 : 0;
    const why = q.querySelector(".why");
    why.classList.remove("d-none", "alert-success", "alert-danger");
    why.classList.add(correct ? "alert-success" : "alert-danger");
  });
  $("#quizScore").textContent = `You scored ${score} out of ${questions.length}`;
});
$("#quiz").addEventListener("reset", () => {
  document.querySelectorAll(".why").forEach((w) => w.classList.add("d-none"));
  $("#quizScore").textContent = "";
});
