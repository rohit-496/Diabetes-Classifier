document.addEventListener('DOMContentLoaded', () => {
    // DOM Elements
    const form = document.getElementById('prediction-form');
    const resetBtn = document.getElementById('btn-reset');
    const presetLowBtn = document.getElementById('preset-low');
    const presetHighBtn = document.getElementById('preset-high');
    const submitBtn = document.getElementById('btn-submit');
    
    // Result Panel State Containers
    const stateIdle = document.getElementById('results-state-idle');
    const stateLoading = document.getElementById('results-state-loading');
    const stateFinished = document.getElementById('results-state-finished');
    const resultsCard = document.querySelector('.results-card');
    
    // Result Value Placeholders
    const riskValueText = document.getElementById('risk-value-text');
    const riskProbabilityText = document.getElementById('risk-probability-text');
    const riskProbabilityBar = document.getElementById('risk-probability-bar');
    const probNoDiabetesText = document.getElementById('prob-no-diabetes-text');
    const probDiabetesText = document.getElementById('prob-diabetes-text');
    const adviceList = document.getElementById('advice-list');
    
    // Feature List
    const features = [
        'Pregnancies', 'Glucose', 'BloodPressure', 'SkinThickness',
        'Insulin', 'BMI', 'DiabetesPedigreeFunction', 'Age'
    ];

    // Profile Presets
    const presets = {
        low: {
            'Pregnancies': 1,
            'Glucose': 89,
            'BloodPressure': 66,
            'SkinThickness': 23,
            'Insulin': 94,
            'BMI': 28.1,
            'DiabetesPedigreeFunction': 0.167,
            'Age': 21
        },
        high: {
            'Pregnancies': 5,
            'Glucose': 166,
            'BloodPressure': 76,
            'SkinThickness': 39,
            'Insulin': 175,
            'BMI': 35.8,
            'DiabetesPedigreeFunction': 0.587,
            'Age': 51
        }
    };

    /* ==========================================================================
       Synchronization (Range Sliders & Numeric Inputs)
       ========================================================================== */
    features.forEach(feature => {
        const slider = document.getElementById(`slider-${feature}`);
        const input = document.getElementById(`input-${feature}`);
        
        if (slider && input) {
            // Slider input event (realtime slide)
            slider.addEventListener('input', () => {
                input.value = slider.value;
            });
            
            // Numeric input event (type value)
            input.addEventListener('input', () => {
                let val = parseFloat(input.value);
                const min = parseFloat(input.min);
                const max = parseFloat(input.max);
                
                if (isNaN(val)) {
                    val = min;
                } else if (val < min) {
                    val = min;
                } else if (val > max) {
                    val = max;
                }
                slider.value = val;
            });
            
            // Sync slider track styling (for cross-browser aesthetic)
            slider.addEventListener('input', updateSliderTrack);
            updateSliderTrack.call(slider);
        }
    });

    function updateSliderTrack() {
        const min = this.min ? parseFloat(this.min) : 0;
        const max = this.max ? parseFloat(this.max) : 100;
        const percentage = ((parseFloat(this.value) - min) / (max - min)) * 100;
        this.style.background = `linear-gradient(to right, var(--color-primary) 0%, var(--color-primary) ${percentage}%, rgba(255, 255, 255, 0.1) ${percentage}%, rgba(255, 255, 255, 0.1) 100%)`;
    }

    /* ==========================================================================
       Preset Profile Loaders
       ========================================================================== */
    function loadPreset(profileType) {
        const profile = presets[profileType];
        if (!profile) return;
        
        Object.keys(profile).forEach(feature => {
            const slider = document.getElementById(`slider-${feature}`);
            const input = document.getElementById(`input-${feature}`);
            
            if (input && slider) {
                input.value = profile[feature];
                slider.value = profile[feature];
                // Force update track style
                updateSliderTrack.call(slider);
            }
        });
        
        // Visual indicator that inputs have updated
        const inputCard = document.querySelector('.input-card');
        inputCard.style.borderColor = profileType === 'low' ? 'var(--color-success)' : 'var(--color-danger)';
        setTimeout(() => {
            inputCard.style.borderColor = 'var(--color-border)';
        }, 1000);
    }

    presetLowBtn.addEventListener('click', () => loadPreset('low'));
    presetHighBtn.addEventListener('click', () => loadPreset('high'));

    /* ==========================================================================
       Form Control Actions (Submit, Reset & State changes)
       ========================================================================== */
    function showState(stateName) {
        stateIdle.classList.remove('state-active');
        stateLoading.classList.remove('state-active');
        stateFinished.classList.remove('state-active');
        
        if (stateName === 'idle') {
            stateIdle.classList.add('state-active');
            resultsCard.classList.remove('risk-low', 'risk-high');
        } else if (stateName === 'loading') {
            stateLoading.classList.add('state-active');
            resultsCard.classList.remove('risk-low', 'risk-high');
        } else if (stateName === 'finished') {
            stateFinished.classList.add('state-active');
        }
    }

    resetBtn.addEventListener('click', () => {
        form.reset();
        // Trigger manual synchronization for sliders
        features.forEach(feature => {
            const slider = document.getElementById(`slider-${feature}`);
            const input = document.getElementById(`input-${feature}`);
            if (slider && input) {
                slider.value = input.value;
                updateSliderTrack.call(slider);
            }
        });
        showState('idle');
    });

    form.addEventListener('submit', async (e) => {
        e.preventDefault();
        
        // Transition state
        showState('loading');
        
        // Assemble form payload
        const payload = {};
        features.forEach(feature => {
            const input = document.getElementById(`input-${feature}`);
            payload[feature.toLowerCase()] = parseFloat(input.value);
        });
        
        // Adjust model key mappings if names are complex
        const correctedPayload = {
            pregnancies: payload.pregnancies,
            glucose: payload.glucose,
            blood_pressure: payload.bloodpressure,
            skin_thickness: payload.skinthickness,
            insulin: payload.insulin,
            bmi: payload.bmi,
            diabetes_pedigree: payload.diabetespedigreefunction,
            age: payload.age
        };

        // Artificial delay for loading spinner realism
        const startTime = Date.now();

        try {
            const response = await fetch('/api/predict', {
                method: 'POST',
                headers: {
                    'Content-Type': 'application/json'
                },
                body: JSON.stringify(correctedPayload)
            });

            if (!response.ok) {
                throw new Error('API server returned error code ' + response.status);
            }

            const data = await response.json();
            
            if (data.error) {
                throw new Error(data.error);
            }

            // Ensure loader runs at least 700ms for visual polish
            const elapsedTime = Date.now() - startTime;
            const remainingTime = Math.max(700 - elapsedTime, 0);
            
            setTimeout(() => {
                renderResult(data);
            }, remainingTime);

        } catch (error) {
            console.error('Prediction request failed:', error);
            setTimeout(() => {
                showState('idle');
                alert(`Error: ${error.message}. Please make sure backend is running.`);
            }, 500);
        }
    });

    /* ==========================================================================
       Render Prediction Results
       ========================================================================== */
    function renderResult(data) {
        showState('finished');
        
        const riskLevel = data.result;
        const probDiabetes = data.probabilities.diabetes;
        const probNoDiabetes = data.probabilities.no_diabetes;
        
        // Update Risk Headers and Panel Class
        riskValueText.textContent = riskLevel;
        resultsCard.classList.remove('risk-low', 'risk-high');
        
        if (data.prediction === 1) {
            resultsCard.classList.add('risk-high');
            document.getElementById('risk-badge-element').className = 'risk-badge risk-high';
        } else {
            resultsCard.classList.add('risk-low');
            document.getElementById('risk-badge-element').className = 'risk-badge risk-low';
        }
        
        // Update Percentages
        riskProbabilityText.textContent = `${(probDiabetes * 100).toFixed(1)}%`;
        probDiabetesText.textContent = `${(probDiabetes * 100).toFixed(1)}%`;
        probNoDiabetesText.textContent = `${(probNoDiabetes * 100).toFixed(1)}%`;
        
        // Animate Risk Progress Bar
        setTimeout(() => {
            riskProbabilityBar.style.width = `${(probDiabetes * 100).toFixed(1)}%`;
            if (data.prediction === 1) {
                riskProbabilityBar.style.background = 'linear-gradient(90deg, var(--color-primary), var(--color-danger))';
            } else {
                riskProbabilityBar.style.background = 'linear-gradient(90deg, var(--color-primary), var(--color-success))';
            }
        }, 50);
        
        // Populate Custom Advice Insights (Replace markdown ** with <strong>)
        adviceList.innerHTML = '';
        if (data.advice && data.advice.length > 0) {
            data.advice.forEach(tip => {
                const li = document.createElement('li');
                // Simple regex helper to convert markdown bold syntax to html strong tags
                li.innerHTML = tip.replace(/\*\*(.*?)\*\*/g, '<strong>$1</strong>');
                adviceList.appendChild(li);
            });
        } else {
            const li = document.createElement('li');
            li.textContent = "Maintain regular metabolic health checks and consult professionals for clinical assessment.";
            adviceList.appendChild(li);
        }
    }
});
