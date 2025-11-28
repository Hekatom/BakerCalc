from django.core.management.base import BaseCommand
from django.contrib.auth import get_user_model
from ingredients.models import UnitType, Unit
from costs.models import EfficiencyUnit, FixedCostType, VariableCostItem
from decimal import Decimal

User = get_user_model()


class Command(BaseCommand):
    help = 'Inicializa datos del sistema: unidades globales y datos opcionales por usuario'

    def add_arguments(self, parser):
        parser.add_argument(
            '--username',
            type=str,
            help='Username del usuario para crear datos iniciales (FixedCostTypes y VariableCostItems)',
        )

    def handle(self, *args, **kwargs):
        username = kwargs.get('username')
        user = None
        
        if username:
            try:
                user = User.objects.get(username=username)
                self.stdout.write(self.style.SUCCESS(f'✓ Usuario encontrado: {user.username}'))
            except User.DoesNotExist:
                self.stdout.write(self.style.ERROR(f'✗ Usuario "{username}" no encontrado'))
                return
        
        self.stdout.write(self.style.SUCCESS('='*70))
        self.stdout.write(self.style.SUCCESS('INICIALIZANDO DATOS DE BAKEBALANCE'))
        self.stdout.write(self.style.SUCCESS('='*70))
        
        # ========== UNIDADES DE MEDIDA (GLOBALES) ==========
        self.stdout.write('\n' + self.style.WARNING('1. UNIDADES DE MEDIDA (GLOBALES - TODOS LOS USUARIOS)'))
        self.stdout.write('-'*70)
        
        # Crear tipos de unidades
        unit_type_peso, created = UnitType.objects.get_or_create(name='Peso')
        unit_type_volumen, created = UnitType.objects.get_or_create(name='Volumen')
        unit_type_unidad, created = UnitType.objects.get_or_create(name='Unidad')
        
        self.stdout.write(self.style.SUCCESS('✓ Tipos de unidades verificados'))
        
        # ========== UNIDADES DE PESO ==========
        peso_units = [
            ('Gramo', 'g', 1, True),
            ('Kilogramo', 'kg', 1000, False),
            ('Miligramo', 'mg', 0.001, False),
            ('Libra', 'lb', 453.592, False),
            ('Onza', 'oz', 28.3495, False),
        ]
        
        peso_created = 0
        for name, abbr, conversion, is_base in peso_units:
            unit, created = Unit.objects.get_or_create(
                name=name,
                abbreviation=abbr,
                unit_type=unit_type_peso,
                defaults={
                    'conversion_to_base': conversion,
                    'is_base': is_base
                }
            )
            if created:
                peso_created += 1
        
        self.stdout.write(self.style.SUCCESS(f'✓ Unidades de peso: {peso_created} nuevas, {len(peso_units)} total (base: gramo)'))
        
        # ========== UNIDADES DE VOLUMEN ==========
        volumen_units = [
            ('Mililitro', 'ml', 1, True),
            ('Litro', 'L', 1000, False),
            ('Taza', 'tz', 240, False),
            ('Cucharada', 'cda', 15, False),
            ('Cucharadita', 'cdita', 5, False),
            ('Galón', 'gal', 3785.41, False),
            ('Onza líquida', 'fl oz', 29.5735, False),
        ]
        
        volumen_created = 0
        for name, abbr, conversion, is_base in volumen_units:
            unit, created = Unit.objects.get_or_create(
                name=name,
                abbreviation=abbr,
                unit_type=unit_type_volumen,
                defaults={
                    'conversion_to_base': conversion,
                    'is_base': is_base
                }
            )
            if created:
                volumen_created += 1
        
        self.stdout.write(self.style.SUCCESS(f'✓ Unidades de volumen: {volumen_created} nuevas, {len(volumen_units)} total (base: mililitro)'))
        
        # ========== UNIDADES ==========
        unidad_units = [
            ('Pieza', 'pz', 1, True),
            ('Paquete', 'paq', 1, False),
            ('Caja', 'cja', 1, False),
            ('Sobre', 'sob', 1, False),
            ('Bolsa', 'bls', 1, False),
        ]
        
        unidad_created = 0
        for name, abbr, conversion, is_base in unidad_units:
            unit, created = Unit.objects.get_or_create(
                name=name,
                abbreviation=abbr,
                unit_type=unit_type_unidad,
                defaults={
                    'conversion_to_base': conversion,
                    'is_base': is_base
                }
            )
            if created:
                unidad_created += 1
        
        self.stdout.write(self.style.SUCCESS(f'✓ Unidades: {unidad_created} nuevas, {len(unidad_units)} total (base: pieza)'))
        
        # ========== UNIDADES DE EFICIENCIA (GLOBALES) ==========
        self.stdout.write('\n' + self.style.WARNING('2. UNIDADES DE EFICIENCIA - TRANSPORTE (GLOBALES)'))
        self.stdout.write('-'*70)
        
        efficiency_units = [
            {
                'code': 'km_per_l',
                'name': 'Kilómetros por Litro (km/L)',
                'description': 'Kilómetros recorridos por litro de combustible. Común en México y países métricos.',
                'conversion_factor': Decimal('1.0'),
            },
            {
                'code': 'l_per_100km',
                'name': 'Litros por 100 km (L/100km)',
                'description': 'Litros consumidos por cada 100 kilómetros. Común en Europa.',
                'conversion_factor': Decimal('-1.0'),
            },
            {
                'code': 'mpg_us',
                'name': 'Millas por Galón US (MPG)',
                'description': 'Millas recorridas por galón estadounidense. Común en USA.',
                'conversion_factor': Decimal('0.425144'),
            },
            {
                'code': 'mpg_uk',
                'name': 'Millas por Galón UK (MPG UK)',
                'description': 'Millas recorridas por galón imperial británico. Común en UK.',
                'conversion_factor': Decimal('0.354006'),
            },
        ]
        
        efficiency_created = 0
        for unit_data in efficiency_units:
            unit, created = EfficiencyUnit.objects.get_or_create(
                code=unit_data['code'],
                defaults={
                    'name': unit_data['name'],
                    'description': unit_data['description'],
                    'conversion_factor': unit_data['conversion_factor'],
                    'is_active': True,
                }
            )
            if created:
                efficiency_created += 1
        
        self.stdout.write(self.style.SUCCESS(f'✓ Unidades de eficiencia: {efficiency_created} nuevas, {len(efficiency_units)} total'))
        
        # ========== DATOS POR USUARIO (OPCIONALES) ==========
        if user:
            self.stdout.write('\n' + self.style.WARNING(f'3. DATOS INICIALES PARA USUARIO: {user.username}'))
            self.stdout.write('-'*70)
            
            # ========== TIPOS DE COSTOS FIJOS ==========
            fixed_cost_types = [
                ('Renta', 'Pago mensual de renta del local o espacio de producción'),
                ('Servicios (Luz)', 'Pago de servicio eléctrico'),
                ('Servicios (Agua)', 'Pago de servicio de agua'),
                ('Servicios (Gas)', 'Pago de servicio de gas'),
                ('Servicios (Internet)', 'Pago de servicio de internet'),
                ('Salarios', 'Pago de nómina y salarios del personal'),
                ('Mantenimiento', 'Gastos de mantenimiento de equipos e instalaciones'),
                ('Seguros', 'Pago de pólizas de seguro'),
                ('Limpieza', 'Productos y servicios de limpieza'),
            ]
            
            fixed_created = 0
            for name, description in fixed_cost_types:
                cost_type, created = FixedCostType.objects.get_or_create(
                    user=user,
                    name=name,
                    defaults={'description': description}
                )
                if created:
                    fixed_created += 1
            
            self.stdout.write(self.style.SUCCESS(f'✓ Tipos de costos fijos: {fixed_created} nuevos, {len(fixed_cost_types)} total'))
            
            # ========== ITEMS DE COSTOS VARIABLES ==========
            variable_cost_items = [
                ('Caja de cartón', 'Empaque de cartón para productos', 15.00, 'pieza'),
                ('Listón satinado', 'Listón decorativo satinado', 8.00, 'metro'),
                ('Moño decorativo', 'Moño para decoración de empaques', 5.00, 'pieza'),
                ('Etiqueta personalizada', 'Etiqueta adhesiva con logo/información', 2.50, 'pieza'),
                ('Bolsa de celofán', 'Bolsa transparente para empaque', 3.00, 'pieza'),
                ('Caja de regalo', 'Caja decorativa para regalo', 25.00, 'pieza'),
                ('Papel seda', 'Papel decorativo para empaque', 1.50, 'hoja'),
                ('Tarjeta de agradecimiento', 'Tarjeta personalizada de agradecimiento', 4.00, 'pieza'),
            ]
            
            variable_created = 0
            for name, description, price, unit in variable_cost_items:
                item, created = VariableCostItem.objects.get_or_create(
                    user=user,
                    name=name,
                    defaults={
                        'description': description,
                        'unit_price': Decimal(str(price)),
                        'unit_name': unit,
                        'is_active': True,
                    }
                )
                if created:
                    variable_created += 1
            
            self.stdout.write(self.style.SUCCESS(f'✓ Items de costos variables: {variable_created} nuevos, {len(variable_cost_items)} total'))
        else:
            self.stdout.write('\n' + self.style.WARNING('3. DATOS POR USUARIO'))
            self.stdout.write('-'*70)
            self.stdout.write(self.style.NOTICE('⚠ No se especificó username, saltando creación de datos por usuario'))
            self.stdout.write(self.style.NOTICE('  Usa: python manage.py init_data --username=tu_usuario'))
        
        # ========== RESUMEN FINAL ==========
        self.stdout.write('\n' + self.style.SUCCESS('='*70))
        self.stdout.write(self.style.SUCCESS('RESUMEN DE INICIALIZACIÓN'))
        self.stdout.write(self.style.SUCCESS('='*70))
        
        self.stdout.write(f'\n📊 ESTADÍSTICAS GLOBALES:')
        self.stdout.write(f'  • Tipos de unidades: {UnitType.objects.count()}')
        self.stdout.write(f'  • Unidades de medida: {Unit.objects.count()}')
        self.stdout.write(f'  • Unidades de eficiencia: {EfficiencyUnit.objects.count()}')
        
        if user:
            self.stdout.write(f'\n📊 ESTADÍSTICAS DE {user.username}:')
            self.stdout.write(f'  • Tipos de costos fijos: {FixedCostType.objects.filter(user=user).count()}')
            self.stdout.write(f'  • Items de costos variables: {VariableCostItem.objects.filter(user=user).count()}')
        
        self.stdout.write(f'\n📝 SISTEMA DE CONVERSIÓN:')
        self.stdout.write('  • PESO: gramo (g) como unidad base')
        self.stdout.write('  • VOLUMEN: mililitro (ml) como unidad base')
        self.stdout.write('  • UNIDAD: pieza (pz) como unidad base')
        
        self.stdout.write(f'\n💡 CÓMO FUNCIONA:')
        self.stdout.write('  1. Cada ingrediente tiene UN SOLO tipo de unidad')
        self.stdout.write('  2. Los precios se registran en cualquier unidad del mismo tipo')
        self.stdout.write('  3. El sistema convierte automáticamente a la unidad base')
        self.stdout.write('  4. Calcula el costo en cualquier otra unidad del mismo tipo')
        
        self.stdout.write(f'\n✨ EJEMPLOS:')
        self.stdout.write('  • Harina (Peso): Compras 5 kg por $100 → Sistema calcula $0.02/g')
        self.stdout.write('  • Leche (Volumen): Compras 1 L por $20 → Sistema calcula $0.02/ml')
        self.stdout.write('  • Huevos (Unidad): Compras 1 caja (30 pz) por $90 → Sistema calcula $3/pz')
        
        self.stdout.write('\n' + self.style.SUCCESS('='*70))
        self.stdout.write(self.style.SUCCESS('✓ ¡INICIALIZACIÓN COMPLETADA!'))
        self.stdout.write(self.style.SUCCESS('='*70))
        
        if user:
            self.stdout.write(self.style.SUCCESS(f'\n🎉 Sistema inicializado para {user.username}\n'))
        else:
            self.stdout.write(self.style.SUCCESS('\n🎉 Datos globales inicializados'))
            self.stdout.write(self.style.NOTICE('💡 Para crear datos de usuario: python manage.py init_data --username=tu_usuario\n'))