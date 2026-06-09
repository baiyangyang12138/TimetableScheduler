from django.http.response import HttpResponse
from django.shortcuts import render, redirect
from django.http import JsonResponse
from django.contrib.auth.decorators import login_required
from .models import *
from .forms import *
from collections import defaultdict
import random

POPULATION_SIZE = 30
NUMB_OF_ELITE_SCHEDULES = 2
TOURNAMENT_SELECTION_SIZE = 8
MUTATION_RATE = 0.05
MAX_GENERATIONS = 100
STAGNATION_LIMIT = 20
VARS = {'generationNum': 0,
        'terminateGens': False}


class Population:
    def __init__(self, size):
        self._size = size
        self._data = data
        self._schedules = [Schedule().initialize() for i in range(size)]

    def getSchedules(self):
        return self._schedules


class Data:
    def __init__(self):
        self._rooms = list(Room.objects.all())
        self._meetingTimes = list(MeetingTime.objects.all())
        self._instructors = list(Instructor.objects.all())
        self._courses = list(Course.objects.prefetch_related('instructors'))
        self._courseGroups = list(CourseGroup.objects.prefetch_related('courses'))
        self._depts = list(Department.objects.prefetch_related('courses'))
        self._sections = list(
            Section.objects.select_related('department').prefetch_related(
                'department__courses__instructors'))
        self._courseGroupByCourse = {}
        for group in self._courseGroups:
            for course in group.courses.all():
                self._courseGroupByCourse.setdefault(course.course_number, group)

    def get_rooms(self):
        return self._rooms

    def get_instructors(self):
        return self._instructors

    def get_courses(self):
        return self._courses

    def get_depts(self):
        return self._depts

    def get_meetingTimes(self):
        return self._meetingTimes

    def get_sections(self):
        return self._sections

    def get_course_groups(self):
        return self._courseGroups

    def get_course_group_for_course(self, course):
        return self._courseGroupByCourse.get(course.course_number)

    def get_schedulable_courses(self, dept):
        courses = list(dept.courses.all())
        course_by_number = {course.course_number: course for course in courses}
        grouped_course_numbers = set()
        selected_courses = []

        for group in self._courseGroups:
            group_courses = [
                course_by_number[course.course_number]
                for course in group.courses.all()
                if course.course_number in course_by_number
            ]
            if group_courses:
                selected_courses.append(random.choice(group_courses))
                grouped_course_numbers.update(
                    course.course_number for course in group_courses)

        selected_courses.extend([
            course for course in courses
            if course.course_number not in grouped_course_numbers
        ])
        return selected_courses


class Class:
    def __init__(self, dept, section, course, course_group=None):
        self.department = dept
        self.course = course
        self.course_group = course_group
        self.instructor = None
        self.meeting_time = None
        self.room = None
        self.section = section

    def get_id(self):
        return self.section_id

    def get_dept(self):
        return self.department

    def get_course(self):
        return self.course

    def get_course_group(self):
        return self.course_group

    def get_instructor(self):
        return self.instructor

    def get_meetingTime(self):
        return self.meeting_time

    def get_room(self):
        return self.room

    def set_instructor(self, instructor):
        self.instructor = instructor

    def set_meetingTime(self, meetingTime):
        self.meeting_time = meetingTime

    def set_room(self, room):
        self.room = room


class Schedule:
    def __init__(self):
        self._data = data
        self._classes = []
        self._numberOfConflicts = 0
        self._fitness = -1
        self._isFitnessChanged = True

    def getClasses(self):
        self._isFitnessChanged = True
        return self._classes

    def getNumbOfConflicts(self):
        return self._numberOfConflicts

    def getFitness(self):
        if self._isFitnessChanged:
            self._fitness = self.calculateFitness()
            self._isFitnessChanged = False
        return self._fitness

    def addCourse(self, data, course, courses, dept, section):
        newClass = Class(
            dept,
            section.section_id,
            course,
            data.get_course_group_for_course(course))

        newClass.set_meetingTime(
            data.get_meetingTimes()[random.randrange(0, len(data.get_meetingTimes()))])

        newClass.set_room(
            data.get_rooms()[random.randrange(0, len(data.get_rooms()))])

        crs_inst = list(course.instructors.all())
        newClass.set_instructor(
            crs_inst[random.randrange(0, len(crs_inst))])

        self._classes.append(newClass)

    def initialize(self):
        sections = data.get_sections()
        for section in sections:
            dept = section.department
            n = section.num_class_in_week

            if n > len(data.get_meetingTimes()):
                n = len(data.get_meetingTimes())

            courses = data.get_schedulable_courses(dept)
            if not courses:
                continue

            for course in courses:
                for i in range(n // len(courses)):
                    self.addCourse(data, course, courses, dept, section)

            random.shuffle(courses)
            for course in courses[:(n % len(courses))]:
                self.addCourse(data, course, courses, dept, section)

        return self

    def calculateFitness(self):
        self._numberOfConflicts = 0
        classes = self.getClasses()

        for i in range(len(classes)):
            # Seating capacity less them course student
            if classes[i].room.seating_capacity < int(classes[i].course.max_numb_students):
                self._numberOfConflicts += 1

            # print(classes[i].course.course_name, classes[i].meeting_time, classes[i].section, classes[i].room, classes[i].instructor)

            for j in range(i + 1, len(classes)):
                # Same course on same day
                if (classes[i].course.course_name == classes[j].course.course_name and \
                    str(classes[i].meeting_time).split()[1] == str(classes[j].meeting_time).split()[1]):
                    self._numberOfConflicts += 1

                # Teacher with lectures in different timetable at same time
                if (classes[i].section != classes[j].section and \
                    classes[i].meeting_time == classes[j].meeting_time and \
                    classes[i].instructor == classes[j].instructor):
                    self._numberOfConflicts += 1

                # Duplicate time in a department
                if (classes[i].section == classes[j].section and \
                    classes[i].meeting_time == classes[j].meeting_time):
                    self._numberOfConflicts += 1

                # A student section should take only one course from a course group.
                if (classes[i].section == classes[j].section and \
                    classes[i].course_group and \
                    classes[i].course_group == classes[j].course_group and \
                    classes[i].course != classes[j].course):
                    self._numberOfConflicts += 1

        return 1 / (self._numberOfConflicts + 1)


class GeneticAlgorithm:
    def evolve(self, population):
        return self._mutatePopulation(self._crossoverPopulation(population))

    def _crossoverPopulation(self, popula):
        crossoverPopula = Population(0)
        for i in range(NUMB_OF_ELITE_SCHEDULES):
            crossoverPopula.getSchedules().append(popula.getSchedules()[i])

        for i in range(NUMB_OF_ELITE_SCHEDULES, POPULATION_SIZE):
            scheduleX = self._tournamentPopulation(popula)
            scheduleY = self._tournamentPopulation(popula)

            crossoverPopula.getSchedules().append(
                self._crossoverSchedule(scheduleX, scheduleY))

        return crossoverPopula

    def _mutatePopulation(self, population):
        for i in range(NUMB_OF_ELITE_SCHEDULES, POPULATION_SIZE):
            self._mutateSchedule(population.getSchedules()[i])
        return population

    def _crossoverSchedule(self, scheduleX, scheduleY):
        crossoverSchedule = Schedule().initialize()
        for i in range(0, len(crossoverSchedule.getClasses())):
            if random.random() > 0.5:
                crossoverSchedule.getClasses()[i] = scheduleX.getClasses()[i]
            else:
                crossoverSchedule.getClasses()[i] = scheduleY.getClasses()[i]
        return crossoverSchedule

    def _mutateSchedule(self, mutateSchedule):
        schedule = Schedule().initialize()
        for i in range(len(mutateSchedule.getClasses())):
            if MUTATION_RATE > random.random():
                mutateSchedule.getClasses()[i] = schedule.getClasses()[i]
        return mutateSchedule

    def _tournamentPopulation(self, popula):
        tournamentPopula = Population(0)

        for i in range(0, TOURNAMENT_SELECTION_SIZE):
            tournamentPopula.getSchedules().append(
                popula.getSchedules()[random.randrange(0, POPULATION_SIZE)])

        # tournamentPopula.getSchedules().sort(key=lambda x: x.getFitness(),reverse=True)
        # return tournamentPopula
        return max(tournamentPopula.getSchedules(), key=lambda x: x.getFitness())



def context_manager(schedule):
    classes = schedule.getClasses()
    context = []
    for i in range(len(classes)):
        clas = {}
        clas['section'] = classes[i].section
        clas['dept'] = classes[i].department.dept_name
        clas['course'] = f'{classes[i].course.course_name} ({classes[i].course.course_number} {classes[i].course.max_numb_students})'
        clas['course_group'] = classes[i].course_group.group_name if classes[i].course_group else 'Required course'
        clas['room'] = f'{classes[i].room.r_number} ({classes[i].room.seating_capacity})'
        clas['instructor'] = f'{classes[i].instructor.name} ({classes[i].instructor.uid})'
        clas['meeting_time'] = [
            classes[i].meeting_time.pid,
            classes[i].meeting_time.day,
            classes[i].meeting_time.time
        ]
        context.append(clas)
    return context


def build_schedule_report(schedule, sections):
    classes = schedule.getClasses()
    total_requested = sum(section.num_class_in_week for section in sections)
    total_scheduled = len(classes)
    conflicts = schedule.getNumbOfConflicts()
    completed_without_conflict = max(total_scheduled - conflicts, 0)
    completion_rate = (
        round((total_scheduled / total_requested) * 100, 1)
        if total_requested else 100
    )
    constraint_rate = (
        round((completed_without_conflict / total_scheduled) * 100, 1)
        if total_scheduled else 100
    )

    section_reports = []
    for section in sections:
        section_classes = [
            clas for clas in classes if clas.section == section.section_id
        ]
        selected_groups = {}
        for clas in section_classes:
            if clas.course_group:
                selected_groups[clas.course_group.group_name] = clas.course

        section_reports.append({
            'section': section,
            'scheduled_count': len(section_classes),
            'completion_rate': round(
                (len(section_classes) / section.num_class_in_week) * 100, 1)
            if section.num_class_in_week else 100,
            'selected_groups': selected_groups.items(),
            'classes': sorted(
                section_classes,
                key=lambda clas: (clas.meeting_time.day, clas.meeting_time.time))
        })

    return {
        'summary': {
            'total_requested': total_requested,
            'total_scheduled': total_scheduled,
            'conflicts': conflicts,
            'completion_rate': completion_rate,
            'constraint_rate': constraint_rate,
            'fitness': round(schedule.getFitness(), 3),
        },
        'sections': section_reports,
    }


def apiGenNum(request):
    return JsonResponse({'genNum': VARS['generationNum']})

def apiterminateGens(request):
    VARS['terminateGens'] = True
    return redirect('home')



@login_required
def timetable(request):
    global data
    random.seed(2)
    data = Data()
    sections = data.get_sections()
    population = Population(POPULATION_SIZE)
    VARS['generationNum'] = 0
    VARS['terminateGens'] = False
    population.getSchedules().sort(key=lambda x: x.getFitness(), reverse=True)
    geneticAlgorithm = GeneticAlgorithm()
    schedule = population.getSchedules()[0]
    bestFitness = schedule.getFitness()
    stagnantGenerations = 0

    while (schedule.getFitness() != 1.0) and (VARS['generationNum'] < MAX_GENERATIONS):
        if VARS['terminateGens']:
            return HttpResponse('')

        population = geneticAlgorithm.evolve(population)
        population.getSchedules().sort(key=lambda x: x.getFitness(), reverse=True)
        schedule = population.getSchedules()[0]
        VARS['generationNum'] += 1

        if schedule.getFitness() > bestFitness:
            bestFitness = schedule.getFitness()
            stagnantGenerations = 0
        else:
            stagnantGenerations += 1

        if stagnantGenerations >= STAGNATION_LIMIT:
            break

        # for c in schedule.getClasses():
        #     print(c.course.course_name, c.meeting_time)
        print(f'\n> Generation #{VARS["generationNum"]}, Fitness: {schedule.getFitness()}')

    return render(
        request, 'timetable.html', {
            'schedule': schedule.getClasses(),
            'sections': sections,
            'report': build_schedule_report(schedule, sections),
            'course_groups': data.get_course_groups(),
            'times': data.get_meetingTimes(),
            'timeSlots': TIME_SLOTS,
            'weekDays': DAYS_OF_WEEK
        })


'''
Page Views
'''

def home(request):
    return render(request, 'index.html', {})


@login_required
def instructorAdd(request):
    form = InstructorForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            return redirect('instructorAdd')
    context = {'form': form}
    return render(request, 'instructorAdd.html', context)


@login_required
def instructorEdit(request):
    context = {'instructors': Instructor.objects.all()}
    return render(request, 'instructorEdit.html', context)


@login_required
def instructorDelete(request, pk):
    inst = Instructor.objects.filter(pk=pk)
    if request.method == 'POST':
        inst.delete()
        return redirect('instructorEdit')


@login_required
def roomAdd(request):
    form = RoomForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            return redirect('roomAdd')
    context = {'form': form}
    return render(request, 'roomAdd.html', context)


@login_required
def roomEdit(request):
    context = {'rooms': Room.objects.all()}
    return render(request, 'roomEdit.html', context)


@login_required
def roomDelete(request, pk):
    rm = Room.objects.filter(pk=pk)
    if request.method == 'POST':
        rm.delete()
        return redirect('roomEdit')


@login_required
def meetingTimeAdd(request):
    form = MeetingTimeForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            return redirect('meetingTimeAdd')
        else:
            print('Invalid')
    context = {'form': form}
    return render(request, 'meetingTimeAdd.html', context)


@login_required
def meetingTimeEdit(request):
    context = {'meeting_times': MeetingTime.objects.all()}
    return render(request, 'meetingTimeEdit.html', context)


@login_required
def meetingTimeDelete(request, pk):
    mt = MeetingTime.objects.filter(pk=pk)
    if request.method == 'POST':
        mt.delete()
        return redirect('meetingTimeEdit')


@login_required
def courseAdd(request):
    form = CourseForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            return redirect('courseAdd')
        else:
            print('Invalid')
    context = {'form': form}
    return render(request, 'courseAdd.html', context)


@login_required
def courseEdit(request):
    instructor = defaultdict(list)
    for course in Course.instructors.through.objects.all():
        course_number = course.course_id
        instructor_name = Instructor.objects.filter(
            id=course.instructor_id).values('name')[0]['name']
        instructor[course_number].append(instructor_name)

    context = {'courses': Course.objects.all(), 'instructor': instructor}
    return render(request, 'courseEdit.html', context)


@login_required
def courseDelete(request, pk):
    crs = Course.objects.filter(pk=pk)
    if request.method == 'POST':
        crs.delete()
        return redirect('courseEdit')


@login_required
def courseGroupAdd(request):
    form = CourseGroupForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            return redirect('courseGroupAdd')
    context = {'form': form}
    return render(request, 'courseGroupAdd.html', context)


@login_required
def courseGroupEdit(request):
    courses = defaultdict(list)
    for group_course in CourseGroup.courses.through.objects.all():
        group_name = CourseGroup.objects.filter(
            id=group_course.coursegroup_id).values('group_name')[0]['group_name']
        course_name = Course.objects.filter(
            course_number=group_course.course_id).values(
                'course_name')[0]['course_name']
        courses[group_name].append(course_name)

    context = {'course_groups': CourseGroup.objects.all(), 'courses': courses}
    return render(request, 'courseGroupEdit.html', context)


@login_required
def courseGroupDelete(request, pk):
    group = CourseGroup.objects.filter(pk=pk)
    if request.method == 'POST':
        group.delete()
        return redirect('courseGroupEdit')


@login_required
def departmentAdd(request):
    form = DepartmentForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            return redirect('departmentAdd')
    context = {'form': form}
    return render(request, 'departmentAdd.html', context)


@login_required
def departmentEdit(request):
    course = defaultdict(list)
    for dept in Department.courses.through.objects.all():
        dept_name = Department.objects.filter(
            id=dept.department_id).values('dept_name')[0]['dept_name']
        course_name = Course.objects.filter(
            course_number=dept.course_id).values(
                'course_name')[0]['course_name']
        course[dept_name].append(course_name)

    context = {'departments': Department.objects.all(), 'course': course}
    return render(request, 'departmentEdit.html', context)


@login_required
def departmentDelete(request, pk):
    dept = Department.objects.filter(pk=pk)
    if request.method == 'POST':
        dept.delete()
        return redirect('departmentEdit')


@login_required
def sectionAdd(request):
    form = SectionForm(request.POST or None)
    if request.method == 'POST':
        if form.is_valid():
            form.save()
            return redirect('sectionAdd')
    context = {'form': form}
    return render(request, 'sectionAdd.html', context)


@login_required
def sectionEdit(request):
    context = {'sections': Section.objects.all()}
    return render(request, 'sectionEdit.html', context)


@login_required
def sectionDelete(request, pk):
    sec = Section.objects.filter(pk=pk)
    if request.method == 'POST':
        sec.delete()
        return redirect('sectionEdit')




'''
Error pages
'''

def error_404(request, exception):
    return render(request,'errors/404.html', {})

def error_500(request, *args, **argv):
    return render(request,'errors/500.html', {})
