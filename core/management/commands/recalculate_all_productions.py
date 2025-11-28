from django.core.management.base import BaseCommand
from recipes.models import RecipeProductionLog


class Command(BaseCommand):
    help = 'Recalcula TODAS las producciones con el nuevo sistema automático de costos fijos'

    def handle(self, *args, **kwargs):
        self.stdout.write(self.style.SUCCESS('='*70))
        self.stdout.write(self.style.SUCCESS('RECALCULANDO TODAS LAS PRODUCCIONES'))
        self.stdout.write(self.style.SUCCESS('='*70))
        
        productions = RecipeProductionLog.objects.all().order_by('production_date')
        total = productions.count()
        
        if total == 0:
            self.stdout.write(self.style.WARNING('No hay producciones para recalcular.'))
            return
        
        self.stdout.write(f'\nTotal de producciones: {total}')
        self.stdout.write('Iniciando recálculo...\n')
        
        updated = 0
        errors = 0
        
        for production in productions:
            try:
                production.recalculate_costs()
                updated += 1
                
                if updated % 10 == 0:
                    self.stdout.write(f'  Procesadas: {updated}/{total}')
                    
            except Exception as e:
                errors += 1
                self.stdout.write(
                    self.style.ERROR(f'  Error en producción {production.id}: {str(e)}')
                )
        
        self.stdout.write('\n' + self.style.SUCCESS('='*70))
        self.stdout.write(self.style.SUCCESS(f'✓ {updated} producciones recalculadas exitosamente'))
        if errors > 0:
            self.stdout.write(self.style.ERROR(f'✗ {errors} errores encontrados'))
        self.stdout.write(self.style.SUCCESS('='*70))
        
        self.stdout.write('\n' + self.style.SUCCESS('Ahora los costos fijos se distribuyen AUTOMÁTICAMENTE:'))
        self.stdout.write('  • Al crear una producción')
        self.stdout.write('  • Al modificar una producción')
        self.stdout.write('  • Al crear/modificar/eliminar un costo fijo')
        self.stdout.write('  • Al eliminar una producción')
        self.stdout.write('\n' + self.style.WARNING('No necesitas hacer nada más. Todo es automático. 🎉\n'))