from sklearn.metrics import precision_recall_fscore_support

def field_metrics(y_true, y_pred):
    keys = sorted(set(y_true) | set(y_pred))
    precision, recall, f1, _ = precision_recall_fscore_support(keys, [y_true.get(k) for k in keys],
                                                                [y_pred.get(k) for k in keys], average=None, zero_division=0)
    return {"precision": precision.tolist(), "recall": recall.tolist(), "f1": f1.tolist()}
