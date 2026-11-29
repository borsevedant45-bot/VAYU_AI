import { DataNotice } from '../layout/DataNotice';

export function CapabilityStatus() {
  return (
    <section className="section-block" id="community-and-travel" aria-labelledby="capability-status-heading">
      <div className="section-intro">
        <p className="eyebrow">05 · SERVICE AVAILABILITY</p>
        <h2 id="capability-status-heading">Community and travel scenarios</h2>
        <p>These results require dedicated backend services and evidence. No illustrative or seeded scenario is presented as real.</p>
      </div>
      <div className="capability-grid">
        <article className="capability-card">
          <h3>Community coordinator</h3>
          <DataNotice kind="unavailable" title="Coordinator mode is deferred.">
            No aggregate coordinator service or request/response contract is implemented. This page collects no student identities, contact details, or individual schedules.
          </DataNotice>
        </article>
        <article className="capability-card">
          <h3>Sustainable transport alternatives</h3>
          <DataNotice kind="unavailable" title="No optimizer-validated transport alternative is available through the API.">
            Household exposure comparison, avoided vehicle kilometres, and estimated CO₂e are separate outputs. No route alternative is returned by the current API, and the reviewed emission-factor registry is empty; vehicle kilometres and CO₂e are therefore not calculated or shown.
          </DataNotice>
        </article>
      </div>
    </section>
  );
}
