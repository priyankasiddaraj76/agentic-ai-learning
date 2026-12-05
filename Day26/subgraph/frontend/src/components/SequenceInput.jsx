
import { Play, RotateCcw } from "lucide-react";

function SequenceInput({
    sequence,
    setSequence,
    onStart,
    loading,
    onReset
}) {

    const baseCount = sequence.length;

    return (

        <section className="panel">

            <div className="panel-heading">

                <div>
                    <h2>DNA Sequence Analysis</h2>

                    <p>
                        Enter a DNA sequence to begin analysis.
                    </p>
                </div>

            </div>

            <label htmlFor="dna-sequence">
                DNA Sequence
            </label>

            <textarea
                id="dna-sequence"
                value={sequence}
                onChange={(event) =>
                    setSequence(
                        event.target.value.toUpperCase()
                    )
                }
                placeholder="Example: ATGCGATACG"
                rows={5}
                disabled={loading}
                spellCheck="false"
            />

            <div className="sequence-meta">

                <span>
                    {baseCount} bases
                </span>

                <span className="sequence-hint">
                    Allowed bases: A, T, G, C
                </span>

            </div>

            <div className="button-group">

                <button
                    className="primary-button"
                    onClick={onStart}
                    disabled={loading || !sequence.trim()}
                >

                    <Play size={17} />

                    {loading ? "Analyzing..." : "Start Analysis"}

                </button>

                <button
                    className="secondary-button"
                    onClick={onReset}
                    disabled={loading}
                >

                    <RotateCcw size={17} />

                    Reset

                </button>

            </div>

        </section>
    );
}

export default SequenceInput;
