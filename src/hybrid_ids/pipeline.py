"""Reloadable cleaned-frame interface, component signals and optional known-category heads."""
from pathlib import Path
from time import perf_counter
import numpy as np
import torch
from models.io import read_json, write_json
from anomaly_detection.reconstruction import reconstruction_error
from .loader import load_components
from .fusion import decision


class HybridPipeline:
    def __init__(self,root,configuration):
        self.root = Path(root)
        self.configuration = configuration
        self.models,self.supervised_transformer,self.normal_transformer,self.metadata = load_components(
            root,configuration['components'],configuration.get('cpu_threads',2))
        self.threshold = float(configuration['components']['autoencoder']['threshold']['value'])
        if not np.isfinite(self.threshold) or self.threshold<=0:
            raise ValueError('A positive frozen anomaly threshold is required')
        self.multiclass_names = {key:self.metadata[key]['class_names'] for key in ['rf_multiclass','xgb_multiclass']}
        if self.multiclass_names['rf_multiclass']!=self.multiclass_names['xgb_multiclass']:
            raise ValueError('Incompatible multiclass mappings')
        for key in ['rf','xgb']:
            if self.models[key].classes_.tolist()!=[0,1]:
                raise ValueError('Binary components must use 0=benign,1=malicious')

    @classmethod
    def load(cls,root,directory):
        return cls(root,read_json(Path(directory)/'configuration.json'))

    def save(self,directory):
        write_json(Path(directory)/'configuration.json',self.configuration)

    def components(self,frame,include_multiclass=True):
        if not len(frame):
            raise ValueError('A nonempty Week 2 cleaned feature frame is required')
        timing = {}
        tick = perf_counter()
        X = self.supervised_transformer.transform(frame,scaled=False).astype('float32')
        timing['supervised_preprocessing_seconds'] = perf_counter()-tick
        tick = perf_counter()
        normal_X = self.normal_transformer.transform(frame,scaled=True).astype('float32')
        timing['ae_preprocessing_seconds'] = perf_counter()-tick
        if not np.isfinite(X).all() or not np.isfinite(normal_X).all():
            raise ValueError('Transformed features overflow float32')
        signals = {}
        for key in ['rf','xgb']:
            tick = perf_counter()
            probabilities = self.models[key].predict_proba(X).astype('float32')
            timing[key+'_seconds'] = perf_counter()-tick
            if probabilities.shape!=(len(frame),2) or not np.isfinite(probabilities).all() or not np.allclose(probabilities.sum(axis=1),1,atol=2e-5):
                raise ValueError('Invalid supervised probabilities')
            signals[key+'_probability'] = probabilities[:,1]
        tick = perf_counter()
        with torch.inference_mode():
            reconstructed = self.models['autoencoder'](torch.from_numpy(normal_X)).cpu().numpy()
        timing['ae_forward_seconds'] = perf_counter()-tick
        tick = perf_counter()
        signals['reconstruction_error'] = reconstruction_error(normal_X,reconstructed)
        timing['ae_error_seconds'] = perf_counter()-tick
        if include_multiclass:
            for key in ['rf_multiclass','xgb_multiclass']:
                tick = perf_counter()
                signals[key+'_probabilities'] = self.models[key].predict_proba(X).astype('float32')
                timing[key+'_seconds'] = perf_counter()-tick
        return signals,timing

    def predict(self,frame,strategy=None,include_multiclass=True):
        start = perf_counter()
        signals,timing = self.components(frame,include_multiclass)
        tick = perf_counter()
        selected = strategy or self.configuration['selected_configuration']
        fused = decision(signals,self.threshold,selected)
        rf_flag = np.asarray(signals['rf_probability'])>0.5
        xgb_flag = np.asarray(signals['xgb_probability'])>0.5
        ae_flag = signals['reconstruction_error']>self.threshold
        event = np.where(fused['prediction']==0,'normal_by_selected_rule',
                         np.where(rf_flag|xgb_flag,'supervised_attack_signal',
                                  np.where(ae_flag,'anomaly_suspicion','fusion_suspicion')))
        output = {**signals,**fused,'anomaly_threshold':self.threshold,
                  'normalized_anomaly_ratio':signals['reconstruction_error']/self.threshold,
                  'rf_binary_prediction':rf_flag.astype(np.int8),'xgb_binary_prediction':xgb_flag.astype(np.int8),
                  'ae_prediction':ae_flag.astype(np.int8),'event_type':event,
                  'dataset':self.configuration['dataset'],'strategy':selected}
        if include_multiclass:
            for key in ['rf_multiclass','xgb_multiclass']:
                probabilities = output[key+'_probabilities']
                ids = probabilities.argmax(axis=1)
                output[key+'_class_id'] = ids
                output[key+'_category'] = np.asarray(self.multiclass_names[key],dtype=object)[ids]
                output[key+'_confidence'] = probabilities.max(axis=1)
        timing['fusion_and_output_seconds'] = perf_counter()-tick
        timing['complete_pipeline_seconds'] = perf_counter()-start
        output['timing'] = timing
        return output
