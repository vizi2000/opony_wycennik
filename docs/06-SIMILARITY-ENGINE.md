# 06 - Similarity Engine

## Cel
Wyszukiwanie podobnych opon gdy brak dokładnego dopasowania.
Algorytm podobieństwa oparty na wagach różnych cech.

## Algorytm Podobieństwa

### Wagi Komponentów
- **Rozmiar**: 40% (szerokość, profil, średnica)
- **Sezon**: 25% (letnia/zimowa/całoroczna)
- **Klasa**: 20% (premium/medium/budget)
- **Rok produkcji**: 10%
- **Indeksy**: 5% (prędkość, nośność)

### Progi Podobieństwa
- **>85%**: Doskonałe dopasowanie
- **70-85%**: Dobre dopasowanie
- **50-70%**: Średnie dopasowanie
- **<50%**: Słabe dopasowanie

## Implementacja

### backend/app/services/similarity_engine.py

```python
from typing import List, Dict, Optional, Tuple
from dataclasses import dataclass
import numpy as np
from sqlalchemy.orm import Session
from app.models.tire import Tire

@dataclass
class TireFeatures:
    """Tire features for similarity comparison"""
    width: int
    profile: int
    diameter: float
    season: str
    tire_class: str
    production_year: int
    speed_index: str
    load_index: int
    brand: str
    model: str

class SimilarityEngine:
    """Calculate tire similarity scores"""

    # Component weights (must sum to 1.0)
    WEIGHTS = {
        'size': 0.40,
        'season': 0.25,
        'class': 0.20,
        'year': 0.10,
        'indices': 0.05
    }

    def calculate_similarity(
        self,
        tire1: TireFeatures,
        tire2: TireFeatures
    ) -> float:
        """
        Calculate similarity score between two tires

        Args:
            tire1: First tire features
            tire2: Second tire features

        Returns:
            Similarity score (0-100)
        """
        scores = {
            'size': self._size_similarity(tire1, tire2),
            'season': self._season_similarity(tire1, tire2),
            'class': self._class_similarity(tire1, tire2),
            'year': self._year_similarity(tire1, tire2),
            'indices': self._indices_similarity(tire1, tire2)
        }

        # Calculate weighted score
        total_score = sum(
            scores[component] * weight
            for component, weight in self.WEIGHTS.items()
        )

        return round(total_score, 1)

    def _size_similarity(
        self,
        tire1: TireFeatures,
        tire2: TireFeatures
    ) -> float:
        """Calculate size similarity (0-100)"""
        score = 100.0

        # Width difference (max 30mm difference = 0 score)
        width_diff = abs(tire1.width - tire2.width)
        if width_diff > 0:
            width_penalty = min(width_diff * 3.33, 100)
            score -= width_penalty * 0.4

        # Profile difference (max 15 difference = 0 score)
        profile_diff = abs(tire1.profile - tire2.profile)
        if profile_diff > 0:
            profile_penalty = min(profile_diff * 6.67, 100)
            score -= profile_penalty * 0.3

        # Diameter difference (must match exactly for good score)
        diameter_diff = abs(tire1.diameter - tire2.diameter)
        if diameter_diff > 0:
            if diameter_diff <= 0.5:
                score -= 20  # Half inch difference
            else:
                score -= 100 * 0.3  # Different diameter

        return max(score, 0.0)

    def _season_similarity(
        self,
        tire1: TireFeatures,
        tire2: TireFeatures
    ) -> float:
        """Calculate season similarity (0-100)"""
        if tire1.season == tire2.season:
            return 100.0

        # All-season matches partially with specific seasons
        if 'all-season' in [tire1.season, tire2.season]:
            return 50.0

        # Different specific seasons don't match
        return 0.0

    def _class_similarity(
        self,
        tire1: TireFeatures,
        tire2: TireFeatures
    ) -> float:
        """Calculate class similarity (0-100)"""
        class_hierarchy = ['budget', 'medium', 'premium']

        try:
            idx1 = class_hierarchy.index(tire1.tire_class)
            idx2 = class_hierarchy.index(tire2.tire_class)
        except ValueError:
            return 50.0  # Unknown class

        diff = abs(idx1 - idx2)
        if diff == 0:
            return 100.0
        elif diff == 1:
            return 60.0  # Adjacent class
        else:
            return 30.0  # Opposite ends

    def _year_similarity(
        self,
        tire1: TireFeatures,
        tire2: TireFeatures
    ) -> float:
        """Calculate year similarity (0-100)"""
        year_diff = abs(tire1.production_year - tire2.production_year)

        if year_diff == 0:
            return 100.0
        elif year_diff == 1:
            return 80.0
        elif year_diff == 2:
            return 60.0
        elif year_diff == 3:
            return 40.0
        else:
            return 20.0

    def _indices_similarity(
        self,
        tire1: TireFeatures,
        tire2: TireFeatures
    ) -> float:
        """Calculate speed/load indices similarity (0-100)"""
        score = 100.0

        # Speed index comparison
        if tire1.speed_index and tire2.speed_index:
            if tire1.speed_index != tire2.speed_index:
                # Allow one step difference
                speed_indices = 'LMNPQRSTUVWHYZ'
                try:
                    idx1 = speed_indices.index(tire1.speed_index)
                    idx2 = speed_indices.index(tire2.speed_index)
                    diff = abs(idx1 - idx2)
                    score -= min(diff * 25, 50)
                except ValueError:
                    score -= 25

        # Load index comparison
        if tire1.load_index and tire2.load_index:
            load_diff = abs(tire1.load_index - tire2.load_index)
            if load_diff > 0:
                score -= min(load_diff * 12.5, 50)

        return max(score, 0.0)


class SimilaritySearch:
    """Search for similar tires in database"""

    def __init__(self, db: Session):
        self.db = db
        self.engine = SimilarityEngine()

    def find_similar(
        self,
        target: TireFeatures,
        limit: int = 10,
        min_score: float = 50.0
    ) -> List[Dict]:
        """
        Find similar tires in database

        Args:
            target: Target tire features
            limit: Maximum results
            min_score: Minimum similarity score

        Returns:
            List of similar tires with scores
        """
        # Pre-filter candidates for performance
        candidates = self._get_candidates(target)

        # Calculate similarity scores
        results = []
        for tire in candidates:
            features = self._tire_to_features(tire)
            score = self.engine.calculate_similarity(target, features)

            if score >= min_score:
                results.append({
                    'tire': tire,
                    'score': score,
                    'match_type': self._get_match_type(score)
                })

        # Sort by score
        results.sort(key=lambda x: x['score'], reverse=True)

        return results[:limit]

    def _get_candidates(
        self,
        target: TireFeatures,
        max_width_diff: int = 30,
        max_profile_diff: int = 15
    ) -> List[Tire]:
        """Get candidate tires for similarity comparison"""
        query = self.db.query(Tire)

        # Filter by size range
        query = query.filter(
            Tire.width.between(
                target.width - max_width_diff,
                target.width + max_width_diff
            ),
            Tire.profile.between(
                target.profile - max_profile_diff,
                target.profile + max_profile_diff
            ),
            Tire.diameter.between(
                target.diameter - 1,
                target.diameter + 1
            )
        )

        # Prioritize same season
        candidates = query.all()

        # Sort by season match first
        candidates.sort(
            key=lambda t: 0 if t.season == target.season else 1
        )

        return candidates[:100]  # Limit candidates for performance

    def _tire_to_features(self, tire: Tire) -> TireFeatures:
        """Convert Tire model to TireFeatures"""
        return TireFeatures(
            width=tire.width,
            profile=tire.profile,
            diameter=float(tire.diameter),
            season=tire.season or 'unknown',
            tire_class=tire.tire_class or 'unknown',
            production_year=tire.production_year or 0,
            speed_index=tire.speed_index or '',
            load_index=tire.load_index or 0,
            brand=tire.brand,
            model=tire.model
        )

    def _get_match_type(self, score: float) -> str:
        """Get match type description"""
        if score >= 85:
            return 'excellent'
        elif score >= 70:
            return 'good'
        elif score >= 50:
            return 'fair'
        else:
            return 'poor'


class SimilarityRecommendation:
    """Generate tire recommendations"""

    def __init__(self, search: SimilaritySearch):
        self.search = search

    def get_alternatives(
        self,
        ean: str,
        max_results: int = 5
    ) -> Dict:
        """
        Get alternative tires for given EAN

        Args:
            ean: Target tire EAN
            max_results: Maximum alternatives

        Returns:
            Dictionary with alternatives and explanation
        """
        # Get original tire
        original = self.search.db.query(Tire).filter(
            Tire.ean == ean
        ).first()

        if not original:
            return {'error': 'Tire not found'}

        # Convert to features
        target = self.search._tire_to_features(original)

        # Find similar
        similar = self.search.find_similar(
            target,
            limit=max_results + 1  # +1 to exclude self
        )

        # Remove self from results
        alternatives = [
            s for s in similar
            if s['tire'].ean != ean
        ][:max_results]

        return {
            'original': {
                'ean': original.ean,
                'brand': original.brand,
                'model': original.model,
                'size': f"{original.width}/{original.profile}R{original.diameter}"
            },
            'alternatives': [
                {
                    'ean': alt['tire'].ean,
                    'brand': alt['tire'].brand,
                    'model': alt['tire'].model,
                    'size': f"{alt['tire'].width}/{alt['tire'].profile}R{alt['tire'].diameter}",
                    'similarity_score': alt['score'],
                    'match_type': alt['match_type'],
                    'differences': self._explain_differences(
                        target,
                        self.search._tire_to_features(alt['tire'])
                    )
                }
                for alt in alternatives
            ]
        }

    def _explain_differences(
        self,
        tire1: TireFeatures,
        tire2: TireFeatures
    ) -> List[str]:
        """Explain differences between tires"""
        differences = []

        # Size differences
        if tire1.width != tire2.width:
            differences.append(f"Width: {tire2.width}mm (vs {tire1.width}mm)")
        if tire1.profile != tire2.profile:
            differences.append(f"Profile: {tire2.profile} (vs {tire1.profile})")
        if tire1.diameter != tire2.diameter:
            differences.append(f"Diameter: {tire2.diameter}\" (vs {tire1.diameter}\")")

        # Other differences
        if tire1.season != tire2.season:
            differences.append(f"Season: {tire2.season}")
        if tire1.tire_class != tire2.tire_class:
            differences.append(f"Class: {tire2.tire_class}")
        if abs(tire1.production_year - tire2.production_year) > 1:
            differences.append(f"Year: {tire2.production_year}")

        return differences


# Usage example
def find_similar_tires(
    db: Session,
    width: int,
    profile: int,
    diameter: float,
    season: str = None,
    limit: int = 10
) -> List[Dict]:
    """
    Find similar tires based on size

    Args:
        db: Database session
        width: Tire width
        profile: Tire profile
        diameter: Rim diameter
        season: Optional season filter
        limit: Maximum results

    Returns:
        List of similar tires with scores
    """
    target = TireFeatures(
        width=width,
        profile=profile,
        diameter=diameter,
        season=season or 'all-season',
        tire_class='medium',
        production_year=2023,
        speed_index='H',
        load_index=91,
        brand='',
        model=''
    )

    search = SimilaritySearch(db)
    return search.find_similar(target, limit=limit)
```

---
Created by The Collective Borg.tools