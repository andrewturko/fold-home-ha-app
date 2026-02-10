/**
 * OpenClaw Pairing Card
 * 
 * A Lovelace card that displays a QR code for pairing the OpenClaw iOS app.
 * Scaning the QR code provides the iOS app with the HA connection URL and token.
 */

// QR Code generation (minimal implementation)
const QRCode = (() => {
  // QR Code generator using canvas
  // Simplified version - for production, use a proper library like qrcode.js
  
  const ERROR_CORRECTION_LEVEL = { L: 1, M: 0, Q: 3, H: 2 };
  
  function generateQR(text, size = 200) {
    // This is a placeholder - in production, include a proper QR library
    // For now, we'll use an external service as fallback
    const encoded = encodeURIComponent(text);
    return `https://api.qrserver.com/v1/create-qr-code/?size=${size}x${size}&data=${encoded}&format=svg`;
  }
  
  return { generateQR };
})();


class OpenClawPairingCard extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this._config = {};
    this._hass = null;
    this._pairing = null;
    this._loading = false;
    this._error = null;
  }

  static getConfigElement() {
    return document.createElement('openclaw-pairing-card-editor');
  }

  static getStubConfig() {
    return {
      title: 'OpenClaw Pairing',
    };
  }

  setConfig(config) {
    this._config = config;
    this._render();
  }

  set hass(hass) {
    this._hass = hass;
    if (!this._pairing && !this._loading) {
      this._generatePairing();
    }
  }

  async _generatePairing() {
    if (!this._hass || this._loading) return;
    
    this._loading = true;
    this._error = null;
    this._render();

    try {
      const response = await this._hass.callWS({ type: 'openclaw/pair' });
      this._pairing = response.pairing;
    } catch (err) {
      console.error('Failed to generate pairing:', err);
      this._error = err.message || 'Failed to generate pairing code';
    }

    this._loading = false;
    this._render();
  }

  _regenerate() {
    this._pairing = null;
    this._generatePairing();
  }

  _render() {
    const title = this._config.title || 'OpenClaw Pairing';

    this.shadowRoot.innerHTML = `
      <style>
        :host {
          display: block;
        }
        ha-card {
          padding: 16px;
        }
        .header {
          display: flex;
          justify-content: space-between;
          align-items: center;
          margin-bottom: 16px;
        }
        .title {
          font-size: 1.2em;
          font-weight: 500;
        }
        .content {
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 16px;
        }
        .qr-container {
          background: white;
          padding: 16px;
          border-radius: 12px;
          display: flex;
          align-items: center;
          justify-content: center;
        }
        .qr-container img {
          width: 200px;
          height: 200px;
        }
        .instructions {
          text-align: center;
          color: var(--secondary-text-color);
          font-size: 0.9em;
          line-height: 1.4;
        }
        .instance-name {
          font-weight: 500;
          color: var(--primary-text-color);
        }
        .loading {
          display: flex;
          flex-direction: column;
          align-items: center;
          gap: 12px;
          padding: 32px;
        }
        .spinner {
          width: 48px;
          height: 48px;
          border: 4px solid var(--divider-color);
          border-top-color: var(--primary-color);
          border-radius: 50%;
          animation: spin 1s linear infinite;
        }
        @keyframes spin {
          to { transform: rotate(360deg); }
        }
        .error {
          color: var(--error-color);
          text-align: center;
          padding: 16px;
        }
        .actions {
          display: flex;
          gap: 8px;
          margin-top: 8px;
        }
        mwc-button {
          --mdc-theme-primary: var(--primary-color);
        }
        .url-info {
          font-size: 0.75em;
          color: var(--secondary-text-color);
          word-break: break-all;
          text-align: center;
          margin-top: 8px;
          padding: 8px;
          background: var(--secondary-background-color);
          border-radius: 4px;
        }
      </style>
      
      <ha-card>
        <div class="header">
          <div class="title">${title}</div>
        </div>
        
        <div class="content">
          ${this._renderContent()}
        </div>
      </ha-card>
    `;

    // Bind regenerate button
    const regenBtn = this.shadowRoot.querySelector('.regenerate-btn');
    if (regenBtn) {
      regenBtn.addEventListener('click', () => this._regenerate());
    }
  }

  _renderContent() {
    if (this._loading) {
      return `
        <div class="loading">
          <div class="spinner"></div>
          <div>Generating pairing code...</div>
        </div>
      `;
    }

    if (this._error) {
      return `
        <div class="error">
          <p>${this._error}</p>
          <mwc-button class="regenerate-btn" raised>Try Again</mwc-button>
        </div>
      `;
    }

    if (!this._pairing) {
      return `
        <div class="loading">
          <div class="spinner"></div>
          <div>Loading...</div>
        </div>
      `;
    }

    const qrData = JSON.stringify(this._pairing);
    const qrUrl = QRCode.generateQR(qrData, 200);

    return `
      <div class="qr-container">
        <img src="${qrUrl}" alt="Pairing QR Code" />
      </div>
      
      <div class="instructions">
        <p>Scan this QR code with the<br/><strong>OpenClaw iOS app</strong> to connect.</p>
        <p class="instance-name">${this._pairing.instanceName || 'Home Assistant'}</p>
      </div>
      
      <div class="url-info">
        ${this._pairing.url}
      </div>
      
      <div class="actions">
        <mwc-button class="regenerate-btn" outlined>
          Regenerate Code
        </mwc-button>
      </div>
    `;
  }

  getCardSize() {
    return 4;
  }
}

// Card editor for Lovelace UI
class OpenClawPairingCardEditor extends HTMLElement {
  constructor() {
    super();
    this.attachShadow({ mode: 'open' });
    this._config = {};
  }

  setConfig(config) {
    this._config = config;
    this._render();
  }

  _render() {
    this.shadowRoot.innerHTML = `
      <style>
        .form {
          display: flex;
          flex-direction: column;
          gap: 16px;
        }
        ha-textfield {
          width: 100%;
        }
      </style>
      
      <div class="form">
        <ha-textfield
          label="Card Title"
          .value="${this._config.title || ''}"
          @input="${this._valueChanged}"
          data-key="title"
        ></ha-textfield>
      </div>
    `;
  }

  _valueChanged(e) {
    const key = e.target.dataset.key;
    const value = e.target.value;
    
    this._config = {
      ...this._config,
      [key]: value,
    };
    
    const event = new CustomEvent('config-changed', {
      detail: { config: this._config },
      bubbles: true,
      composed: true,
    });
    this.dispatchEvent(event);
  }
}

// Register custom elements
customElements.define('openclaw-pairing-card', OpenClawPairingCard);
customElements.define('openclaw-pairing-card-editor', OpenClawPairingCardEditor);

// Register with Lovelace
window.customCards = window.customCards || [];
window.customCards.push({
  type: 'openclaw-pairing-card',
  name: 'OpenClaw Pairing',
  description: 'Display a QR code to pair the OpenClaw iOS app',
  preview: true,
  documentationURL: 'https://github.com/andrewturko/openclaw-ha-integration',
});

console.info(
  '%c OPENCLAW PAIRING CARD %c v0.1.0 ',
  'color: white; background: #3498db; font-weight: bold;',
  'color: #3498db; background: white; font-weight: bold;'
);
