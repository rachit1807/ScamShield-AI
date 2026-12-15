import { useState } from "react";
import { ArrowRight, BookOpen, CheckCircle2, CircleHelp, RotateCcw } from "lucide-react";
import { Link } from "react-router-dom";
import { LoadState, PageHeading } from "../components/Layout";
import { useSession } from "../context/Session";
import { useRemote } from "../hooks/useRemote";

export function Library() {
  const remote = useRemote("/library");
  const [filter, setFilter] = useState("");
  const cards =
    remote.data?.filter((card) => card.category.toLowerCase().includes(filter.toLowerCase())) || [];
  return (
    <div className="shell page">
      <PageHeading icon={BookOpen} tag="Awareness" title="Scam Library">
        Recognise common scams through representative examples, warning signs and next steps.
      </PageHeading>
      <div className="field search-library">
        <label htmlFor="library-filter">Filter by scam type</label>
        <input
          id="library-filter"
          value={filter}
          onChange={(event) => setFilter(event.target.value)}
          placeholder="Try KYC or courier"
        />
      </div>
      <LoadState {...remote}>
        <div className="card-grid">
          {cards.map((card) => (
            <article className="card library-card" key={card.category}>
              <div className="feature-icon">
                <BookOpen size={22} />
              </div>
              <h2>{card.category}</h2>
              <p>{card.method}</p>
              <blockquote>{card.example}</blockquote>
              <h3>Warning signs</h3>
              <ul>
                {card.signs.map((sign) => (
                  <li key={sign}>{sign}</li>
                ))}
              </ul>
              <h3>What to do</h3>
              <p>{card.action}</p>
            </article>
          ))}
        </div>
        {!cards.length && <p className="card empty-state">No scam categories match your search.</p>}
      </LoadState>
      <p className="privacy-line muted mt-6">
        Read documented fraud patterns in the{" "}
        <a
          href="https://www.rbi.org.in/commonman/Upload/english/Content/PDFs/English%20BEAWARE.pdf"
          target="_blank"
          rel="noreferrer"
        >
          RBI BE(A)WARE booklet
        </a>
        .
      </p>
    </div>
  );
}

export function Quiz() {
  const remote = useRemote("/quiz");
  const { api } = useSession();
  const [index, setIndex] = useState(0);
  const [chosen, setChosen] = useState(null);
  const [answer, setAnswer] = useState(null);
  const [score, setScore] = useState(0);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const questions = remote.data || [];
  const question = questions[index];
  async function choose(choice) {
    setChosen(choice);
    setBusy(true);
    setError("");
    try {
      const response = await api(`/quiz/${question.id}/answer?choice=${choice}`, {
        method: "POST",
      });
      setAnswer(response);
      setScore((current) => current + Number(response.correct));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusy(false);
    }
  }
  function next() {
    setChosen(null);
    setAnswer(null);
    setIndex((current) => current + 1);
  }
  function restart() {
    setChosen(null);
    setAnswer(null);
    setIndex(0);
    setScore(0);
  }
  return (
    <div className="shell page narrow">
      <PageHeading icon={CircleHelp} tag="Awareness" title="Spot the Scam">
        Choose what you would do in each situation.
      </PageHeading>
      <LoadState {...remote}>
        {question ? (
          <section className="card quiz-card">
            <div className="quiz-progress">
              <span>
                Question {index + 1} of {questions.length}
              </span>
              <progress value={index + 1} max={questions.length} />
            </div>
            <h2>{question.prompt}</h2>
            <div className="quiz-options">
              {question.choices.map((option, choice) => (
                <button
                  key={option}
                  disabled={busy || answer !== null}
                  className={
                    answer?.answer === choice
                      ? "correct"
                      : answer && chosen === choice
                        ? "incorrect"
                        : ""
                  }
                  onClick={() => choose(choice)}
                >
                  {option}
                </button>
              ))}
            </div>
            {error && (
              <p role="alert" className="error-panel">
                {error}
              </p>
            )}
            {answer && (
              <div className="inline-notice" role="status">
                <p>
                  <strong>{answer.correct ? "Correct." : "Review the highlighted answer."}</strong>{" "}
                  {answer.explanation}
                </p>
                <button className="button primary compact" onClick={next}>
                  {index + 1 === questions.length ? "See score" : "Next question"}{" "}
                  <ArrowRight size={16} />
                </button>
              </div>
            )}
          </section>
        ) : (
          <section className="card empty-state">
            <CheckCircle2 size={33} />
            <h2>
              {score} / {questions.length} correct
            </h2>
            <p>Try the quiz again or review the warning signs in the library.</p>
            <div className="button-row">
              <button className="button secondary" onClick={restart}>
                <RotateCcw size={17} /> Try again
              </button>
              <Link className="button primary" to="/library">
                Open Scam Library
              </Link>
            </div>
          </section>
        )}
      </LoadState>
    </div>
  );
}
